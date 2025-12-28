from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import cv2
import numpy as np
from rembg import remove
from PIL import Image
import io
import uvicorn
from typing import Optional, List
import logging
from pydantic import BaseModel, Field
from enum import Enum
import base64
from contextlib import asynccontextmanager

# Importar configuración
from config import settings

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Inicializar rate limiter
limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manejo del ciclo de vida de la aplicación"""
    logger.info("🚀 Iniciando servicio de eliminación de fondos")
    yield
    logger.info("🛑 Cerrando servicio")

app = FastAPI(
    title="Microservicio de Eliminación de Fondos",
    description="API para remover fondos de imágenes usando IA y chroma key",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Enums para tipos soportados
class ColorRange(str, Enum):
    GREEN = "green"
    BLUE = "blue"
    WHITE = "white"
    RED = "red"

class ImageFormat(str, Enum):
    PNG = "png"
    JPEG = "jpeg"
    JPG = "jpg"
    WEBP = "webp"

# Modelos Pydantic
class ProcessingResponse(BaseModel):
    filename: str
    status: str
    message: Optional[str] = None
    size_bytes: Optional[int] = None

class BatchResponse(BaseModel):
    total: int
    successful: int
    failed: int
    results: List[ProcessingResponse]

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str

# Validaciones
def validate_image_file(file: UploadFile) -> None:
    """Valida que el archivo sea una imagen válida"""
    if not file.content_type:
        raise HTTPException(status_code=400, detail="Tipo de contenido no especificado")
    
    if not file.content_type.startswith('image/'):
        raise HTTPException(
            status_code=400, 
            detail=f"Tipo de archivo no soportado: {file.content_type}"
        )
    
    # Validar extensión
    ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    valid_extensions = [fmt.value for fmt in ImageFormat]
    
    if ext not in valid_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Extensión no soportada: .{ext}. Use: {', '.join(valid_extensions)}"
        )

async def validate_file_size(file: UploadFile) -> bytes:
    """Lee y valida el tamaño del archivo"""
    contents = await file.read()
    
    if len(contents) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Archivo muy grande. Máximo: {settings.MAX_FILE_SIZE_MB}MB"
        )
    
    if len(contents) < 100:  # Mínimo razonable
        raise HTTPException(
            status_code=400,
            detail="Archivo corrupto o vacío"
        )
    
    return contents

class BackgroundRemover:
    """Clase para manejar la eliminación de fondos"""
    
    COLOR_RANGES = {
        ColorRange.GREEN: (np.array([35, 40, 40]), np.array([85, 255, 255])),
        ColorRange.BLUE: (np.array([100, 50, 50]), np.array([130, 255, 255])),
        ColorRange.WHITE: (np.array([0, 0, 200]), np.array([180, 30, 255])),
        ColorRange.RED: (np.array([0, 50, 50]), np.array([10, 255, 255]))
    }
    
    @staticmethod
    def remove_background_ai(image_bytes: bytes) -> bytes:
        """
        Elimina el fondo usando IA (rembg)
        
        Args:
            image_bytes: Bytes de la imagen
            
        Returns:
            bytes: Imagen procesada en formato PNG con canal alpha
            
        Raises:
            HTTPException: Si hay error en el procesamiento
        """
        try:
            logger.info(f"Procesando con IA - Tamaño entrada: {len(image_bytes)} bytes")
            output = remove(image_bytes)
            logger.info(f"Procesamiento exitoso - Tamaño salida: {len(output)} bytes")
            return output
        except MemoryError:
            logger.error("Error de memoria al procesar imagen")
            raise HTTPException(
                status_code=507,
                detail="Imagen muy grande para procesar. Reduzca el tamaño."
            )
        except Exception as e:
            logger.error(f"Error en eliminación con IA: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error procesando imagen: {str(e)}"
            )
    
    @classmethod
    def remove_background_chroma(
        cls, 
        image_bytes: bytes, 
        color_range: ColorRange = ColorRange.GREEN
    ) -> bytes:
        """
        Elimina fondo por color (chroma key)
        
        Args:
            image_bytes: Bytes de la imagen
            color_range: Color a eliminar
            
        Returns:
            bytes: Imagen procesada en formato PNG
            
        Raises:
            HTTPException: Si hay error en el procesamiento
        """
        try:
            # Convertir bytes a imagen
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                raise ValueError("No se pudo decodificar la imagen")
            
            logger.info(f"Procesando chroma {color_range.value} - Dimensiones: {img.shape}")
            
            # Convertir a HSV
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            
            # Obtener rango de color
            lower, upper = cls.COLOR_RANGES.get(
                color_range, 
                cls.COLOR_RANGES[ColorRange.GREEN]
            )
            
            # Crear máscara
            mask = cv2.inRange(hsv, lower, upper)
            
            # Operaciones morfológicas
            kernel = np.ones((3, 3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            
            # Suavizar bordes
            mask = cv2.GaussianBlur(mask, (5, 5), 0)
            
            # Crear imagen RGBA
            b, g, r = cv2.split(img)
            alpha = 255 - mask
            img_rgba = cv2.merge([b, g, r, alpha])
            
            # Convertir a bytes
            success, buffer = cv2.imencode('.png', img_rgba)
            if not success:
                raise ValueError("Error al codificar imagen resultante")
            
            return buffer.tobytes()
            
        except Exception as e:
            logger.error(f"Error en eliminación por chroma: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error procesando imagen con chroma key: {str(e)}"
            )

# Instancia del removedor de fondos
bg_remover = BackgroundRemover()

# ==================== ENDPOINTS ====================

@app.get("/", tags=["Info"])
async def root():
    """Información del servicio"""
    return {
        "service": "Microservicio de Eliminación de Fondos",
        "version": "2.0.0",
        "status": "operational",
        "endpoints": {
            "GET /": "Esta página",
            "GET /health": "Estado del servicio",
            "GET /docs": "Documentación interactiva (Swagger)",
            "GET /redoc": "Documentación alternativa (ReDoc)",
            "POST /remove-bg-ai": "Eliminación con IA",
            "POST /remove-bg-chroma": "Eliminación por color (chroma key)",
            "POST /remove-bg-batch": "Procesamiento por lotes"
        },
        "limits": {
            "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
            "max_batch_files": settings.MAX_BATCH_FILES,
            "rate_limit": "20 requests/minute"
        }
    }

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Verificar estado del servicio"""
    return HealthResponse(
        status="healthy",
        service="background-removal",
        version="2.0.0"
    )

@app.post("/remove-bg-ai", tags=["Processing"])
@limiter.limit("20/minute")
async def remove_background_ai_endpoint(
    request: Request,
    file: UploadFile = File(..., description="Imagen a procesar")
):
    """
    Elimina el fondo de una imagen usando IA (rembg)
    
    - **file**: Imagen en formato JPG, PNG, WEBP
    - **Retorna**: Imagen PNG con fondo transparente
    
    **Límites:**
    - Tamaño máximo: 10MB
    - Rate limit: 20 requests/minuto
    """
    validate_image_file(file)
    contents = await validate_file_size(file)
    
    try:
        logger.info(f"[AI] Procesando: {file.filename} ({len(contents)} bytes)")
        result = bg_remover.remove_background_ai(contents)
        
        return StreamingResponse(
            io.BytesIO(result),
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="nobg_{file.filename}"',
                "X-Processed-Size": str(len(result))
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/remove-bg-chroma", tags=["Processing"])
@limiter.limit("20/minute")
async def remove_background_chroma_endpoint(
    request: Request,
    file: UploadFile = File(..., description="Imagen a procesar"),
    color: ColorRange = ColorRange.GREEN
):
    """
    Elimina el fondo de una imagen por color (chroma key)
    
    - **file**: Imagen a procesar
    - **color**: Color de fondo a eliminar (green, blue, white, red)
    - **Retorna**: Imagen PNG con fondo transparente
    
    **Límites:**
    - Tamaño máximo: 10MB
    - Rate limit: 20 requests/minuto
    """
    validate_image_file(file)
    contents = await validate_file_size(file)
    
    try:
        logger.info(f"[CHROMA] Procesando: {file.filename} - Color: {color.value}")
        result = bg_remover.remove_background_chroma(contents, color)
        
        return StreamingResponse(
            io.BytesIO(result),
            media_type="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="chroma_{color.value}_{file.filename}"',
                "X-Processed-Size": str(len(result))
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/remove-bg-batch", response_model=BatchResponse, tags=["Processing"])
@limiter.limit("5/minute")
async def remove_background_batch_endpoint(
    request: Request,
    files: List[UploadFile] = File(..., description="Lista de imágenes")
):
    """
    Procesa múltiples imágenes eliminando el fondo
    
    - **files**: Lista de imágenes (máximo 10)
    - **Retorna**: JSON con resultados y datos en base64
    
    **Límites:**
    - Máximo 10 imágenes por lote
    - Tamaño máximo por imagen: 10MB
    - Rate limit: 5 requests/minuto
    """
    if len(files) > settings.MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Máximo {settings.MAX_BATCH_FILES} archivos por lote"
        )
    
    results = []
    successful = 0
    
    for file in files:
        try:
            validate_image_file(file)
            contents = await validate_file_size(file)
            processed = bg_remover.remove_background_ai(contents)
            
            # Convertir a base64
            processed_b64 = base64.b64encode(processed).decode('utf-8')
            
            results.append(ProcessingResponse(
                filename=file.filename,
                status="success",
                size_bytes=len(processed)
            ))
            successful += 1
            
        except HTTPException as e:
            results.append(ProcessingResponse(
                filename=file.filename,
                status="error",
                message=e.detail
            ))
        except Exception as e:
            results.append(ProcessingResponse(
                filename=file.filename,
                status="error",
                message=str(e)
            ))
    
    return BatchResponse(
        total=len(files),
        successful=successful,
        failed=len(files) - successful,
        results=results
    )

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
