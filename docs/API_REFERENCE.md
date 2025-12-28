# 📖 Referencia de API

Documentación completa de todos los endpoints de la API de Eliminación de Fondos.

## 📍 Base URL

```
http://localhost:8000
```

En producción:
```
https://tu-dominio.com
```

## 🔐 Autenticación

Actualmente la API no requiere autenticación. En versiones futuras se implementará JWT.

## 📊 Rate Limits

| Endpoint | Límite |
|----------|--------|
| `/remove-bg-ai` | 20 requests/minuto |
| `/remove-bg-chroma` | 20 requests/minuto |
| `/remove-bg-batch` | 5 requests/minuto |
| Otros | Sin límite |

## 📋 Endpoints

### 1. Información del Servicio

```http
GET /
```

Devuelve información general sobre el servicio y sus capacidades.

**Response 200**
```json
{
  "service": "Microservicio de Eliminación de Fondos",
  "version": "2.0.0",
  "status": "operational",
  "endpoints": {
    "GET /": "Esta página",
    "GET /health": "Estado del servicio",
    "POST /remove-bg-ai": "Eliminación con IA",
    "POST /remove-bg-chroma": "Eliminación por color",
    "POST /remove-bg-batch": "Procesamiento por lotes"
  },
  "limits": {
    "max_file_size_mb": 10,
    "max_batch_files": 10,
    "rate_limit": "20 requests/minute"
  }
}
```

---

### 2. Health Check

```http
GET /health
```

Endpoint para verificar el estado del servicio. Útil para monitoring y load balancers.

**Response 200**
```json
{
  "status": "healthy",
  "service": "background-removal",
  "version": "2.0.0"
}
```

**Response 503** (Servicio no disponible)
```json
{
  "status": "unhealthy",
  "service": "background-removal",
  "error": "Database connection failed"
}
```

---

### 3. Eliminación con IA

```http
POST /remove-bg-ai
```

Elimina el fondo de una imagen usando inteligencia artificial (modelo rembg).

**Headers**
```
Content-Type: multipart/form-data
```

**Parameters**

| Nombre | Tipo | Requerido | Descripción |
|--------|------|-----------|-------------|
| file | File | Sí | Imagen a procesar (JPG, PNG, WEBP) |

**Request Example**

```bash
curl -X POST "http://localhost:8000/remove-bg-ai" \
  -H "accept: image/png" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@photo.jpg"
```

```python
import requests

url = "http://localhost:8000/remove-bg-ai"
files = {"file": open("photo.jpg", "rb")}
response = requests.post(url, files=files)

with open("output.png", "wb") as f:
    f.write(response.content)
```

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const response = await fetch('http://localhost:8000/remove-bg-ai', {
  method: 'POST',
  body: formData
});

const blob = await response.blob();
const url = URL.createObjectURL(blob);
```

**Response 200**
```
Content-Type: image/png
Content-Disposition: attachment; filename="nobg_photo.jpg"
X-Processed-Size: 142857

[Binary PNG data with transparent background]
```

**Response 400** (Bad Request)
```json
{
  "detail": "El archivo debe ser una imagen"
}
```

**Response 413** (Payload Too Large)
```json
{
  "detail": "Archivo muy grande. Máximo: 10MB"
}
```

**Response 429** (Too Many Requests)
```json
{
  "detail": "Rate limit exceeded: 20 per 1 minute"
}
```

**Response 500** (Internal Server Error)
```json
{
  "detail": "Error procesando imagen: [error message]"
}
```

**Response 507** (Insufficient Storage)
```json
{
  "detail": "Imagen muy grande para procesar. Reduzca el tamaño."
}
```

---

### 4. Eliminación con Chroma Key

```http
POST /remove-bg-chroma
```

Elimina el fondo basándose en un color específico (chroma key).

**Headers**
```
Content-Type: multipart/form-data
```

**Parameters**

| Nombre | Tipo | Requerido | Default | Descripción |
|--------|------|-----------|---------|-------------|
| file | File | Sí | - | Imagen a procesar |
| color | String | No | "green" | Color a eliminar: green, blue, white, red |

**Request Example**

```bash
# Eliminar fondo verde (default)
curl -X POST "http://localhost:8000/remove-bg-chroma" \
  -F "file=@greenscreen.jpg"

# Eliminar fondo azul
curl -X POST "http://localhost:8000/remove-bg-chroma?color=blue" \
  -F "file=@bluescreen.jpg"
```

```python
import requests

url = "http://localhost:8000/remove-bg-chroma"
files = {"file": open("greenscreen.jpg", "rb")}
params = {"color": "green"}

response = requests.post(url, files=files, params=params)
```

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const response = await fetch(
  'http://localhost:8000/remove-bg-chroma?color=blue',
  {
    method: 'POST',
    body: formData
  }
);
```

**Response 200**
```
Content-Type: image/png
Content-Disposition: attachment; filename="chroma_green_greenscreen.jpg"
X-Processed-Size: 156432

[Binary PNG data with transparent background]
```

**Response 400** (Invalid Color)
```json
{
  "detail": "Color debe ser uno de: green, blue, white, red"
}
```

**Color Ranges**

| Color | HSV Lower | HSV Upper | Uso Común |
|-------|-----------|-----------|-----------|
| green | [35, 40, 40] | [85, 255, 255] | Pantalla verde estándar |
| blue | [100, 50, 50] | [130, 255, 255] | Pantalla azul |
| white | [0, 0, 200] | [180, 30, 255] | Fondos blancos |
| red | [0, 50, 50] | [10, 255, 255] | Fondos rojos |

---

### 5. Procesamiento por Lotes

```http
POST /remove-bg-batch
```

Procesa múltiples imágenes en una sola petición.

**Headers**
```
Content-Type: multipart/form-data
```

**Parameters**

| Nombre | Tipo | Requerido | Descripción |
|--------|------|-----------|-------------|
| files | File[] | Sí | Lista de imágenes (máx. 10) |

**Request Example**

```bash
curl -X POST "http://localhost:8000/remove-bg-batch" \
  -F "files=@image1.jpg" \
  -F "files=@image2.jpg" \
  -F "files=@image3.png"
```

```python
import requests

url = "http://localhost:8000/remove-bg-batch"
files = [
    ("files", open("image1.jpg", "rb")),
    ("files", open("image2.jpg", "rb")),
    ("files", open("image3.png", "rb"))
]

response = requests.post(url, files=files)
data = response.json()
```

```javascript
const formData = new FormData();
Array.from(fileInput.files).forEach(file => {
  formData.append('files', file);
});

const response = await fetch('http://localhost:8000/remove-bg-batch', {
  method: 'POST',
  body: formData
});

const data = await response.json();
```

**Response 200**
```json
{
  "total": 3,
  "successful": 2,
  "failed": 1,
  "results": [
    {
      "filename": "image1.jpg",
      "status": "success",
      "size_bytes": 145678
    },
    {
      "filename": "image2.jpg",
      "status": "success",
      "size_bytes": 198234
    },
    {
      "filename": "image3.png",
      "status": "error",
      "message": "Archivo muy grande. Máximo: 10MB"
    }
  ]
}
```

**Response 400** (Too Many Files)
```json
{
  "detail": "Máximo 10 archivos por lote"
}
```

---

## 🔧 Configuración

### Variables de Entorno

| Variable | Tipo | Default | Descripción |
|----------|------|---------|-------------|
| `PORT` | int | 8000 | Puerto del servidor |
| `HOST` | string | "0.0.0.0" | Host del servidor |
| `DEBUG` | bool | false | Modo debug |
| `MAX_FILE_SIZE_MB` | int | 10 | Tamaño máximo de archivo |
| `MAX_BATCH_FILES` | int | 10 | Máximo de archivos por lote |
| `CORS_ORIGINS` | list | ["http://localhost"] | Orígenes CORS permitidos |
| `RATE_LIMIT_PER_MINUTE` | int | 20 | Rate limit por minuto |
| `LOG_LEVEL` | string | "INFO" | Nivel de logging |

---

## 📊 Response Codes

| Code | Significado | Cuándo Ocurre |
|------|-------------|---------------|
| 200 | OK | Procesamiento exitoso |
| 400 | Bad Request | Parámetros inválidos, tipo de archivo incorrecto |
| 413 | Payload Too Large | Archivo muy grande |
| 422 | Unprocessable Entity | Parámetros faltantes o inválidos |
| 429 | Too Many Requests | Rate limit excedido |
| 500 | Internal Server Error | Error en el procesamiento |
| 507 | Insufficient Storage | Sin memoria para procesar |

---

## 🚨 Manejo de Errores

Todos los errores siguen el formato estándar de FastAPI:

```json
{
  "detail": "Descripción del error"
}
```

### Errores Comunes

**Archivo no es imagen**
```json
{
  "detail": "Tipo de archivo no soportado: text/plain"
}
```

**Extensión no soportada**
```json
{
  "detail": "Extensión no soportada: .gif. Use: png, jpeg, jpg, webp"
}
```

**Archivo muy grande**
```json
{
  "detail": "Archivo muy grande. Máximo: 10MB"
}
```

**Rate limit excedido**
```json
{
  "detail": "Rate limit exceeded: 20 per 1 minute"
}
```

**Color inválido en chroma**
```json
{
  "detail": "Color debe ser uno de: green, blue, white, red"
}
```

---

## 📝 Ejemplos Completos

### Python - Procesamiento Simple

```python
import requests
from pathlib import Path

def remove_background(image_path: str, output_path: str = "output.png"):
    """Elimina el fondo de una imagen"""
    url = "http://localhost:8000/remove-bg-ai"
    
    with open(image_path, "rb") as f:
        files = {"file": f}
        response = requests.post(url, files=files)
    
    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"✅ Guardado en {output_path}")
        return True
    else:
        print(f"❌ Error: {response.json()['detail']}")
        return False

# Uso
remove_background("photo.jpg", "photo_nobg.png")
```

### Python - Procesamiento por Lotes

```python
import requests
import base64
from pathlib import Path

def batch_remove_background(image_paths: list):
    """Procesa múltiples imágenes"""
    url = "http://localhost:8000/remove-bg-batch"
    
    files = [("files", open(path, "rb")) for path in image_paths]
    response = requests.post(url, files=files)
    
    for f in files:
        f[1].close()
    
    if response.status_code == 200:
        data = response.json()
        print(f"Total: {data['total']}, Exitosos: {data['successful']}")
        
        for result in data['results']:
            if result['status'] == 'success':
                print(f"✅ {result['filename']}")
            else:
                print(f"❌ {result['filename']}: {result['message']}")
    
    return response.json()

# Uso
images = ["img1.jpg", "img2.jpg", "img3.png"]
batch_remove_background(images)
```

### JavaScript/Node.js - Con Axios

```javascript
const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');

async function removeBackground(imagePath, outputPath = 'output.png') {
  const formData = new FormData();
  formData.append('file', fs.createReadStream(imagePath));

  try {
    const response = await axios.post(
      'http://localhost:8000/remove-bg-ai',
      formData,
      {
        headers: formData.getHeaders(),
        responseType: 'arraybuffer'
      }
    );

    fs.writeFileSync(outputPath, response.data);
    console.log(`✅ Guardado en ${outputPath}`);
    return true;
  } catch (error) {
    console.error('❌ Error:', error.response?.data || error.message);
    return false;
  }
}

// Uso
removeBackground('photo.jpg', 'photo_nobg.png');
```

### React - Componente de Upload

```jsx
import React, { useState } from 'react';

function BackgroundRemover() {
  const [image, setImage] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!image) return;

    setProcessing(true);
    const formData = new FormData();
    formData.append('file', image);

    try {
      const response = await fetch('http://localhost:8000/remove-bg-ai', {
        method: 'POST',
        body: formData
      });

      if (response.ok) {
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        setResult(url);
      } else {
        const error = await response.json();
        alert(`Error: ${error.detail}`);
      }
    } catch (error) {
      alert(`Error: ${error.message}`);
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div>
      <form onSubmit={handleSubmit}>
        <input
          type="file"
          accept="image/*"
          onChange={(e) => setImage(e.target.files[0])}
        />
        <button type="submit" disabled={!image || processing}>
          {processing ? 'Procesando...' : 'Eliminar Fondo'}
        </button>
      </form>

      {result && (
        <div>
          <h3>Resultado:</h3>
          <img src={result} alt="Sin fondo" />
          <a href={result} download="nobg.png">Descargar</a>
        </div>
      )}
    </div>
  );
}
```

---

## 🔍 Testing

### Health Check
```bash
curl http://localhost:8000/health
```

### Procesamiento Simple
```bash
curl -X POST "http://localhost:8000/remove-bg-ai" \
  -F "file=@test.jpg" \
  -o output.png
```

### Con Verbose
```bash
curl -v -X POST "http://localhost:8000/remove-bg-ai" \
  -F "file=@test.jpg" \
  -o output.png
```

### Verificar Headers
```bash
curl -I -X POST "http://localhost:8000/remove-bg-ai" \
  -F "file=@test.jpg"
```

---

## 📚 Recursos Adicionales

- [Swagger UI](http://localhost:8000/docs) - Documentación interactiva
- [ReDoc](http://localhost:8000/redoc) - Documentación alternativa
- [GitHub](https://github.com/tu-repo) - Código fuente
- [Issues](https://github.com/tu-repo/issues) - Reportar bugs

---

**Última actualización:** 2024-12-28  
**Versión de API:** 2.0.0
