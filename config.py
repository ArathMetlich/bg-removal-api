from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache

class Settings(BaseSettings):
    """Configuración centralizada de la aplicación"""
    
    # Información del servicio
    APP_NAME: str = "Background Removal API"
    VERSION: str = "2.0.0"
    DEBUG: bool = False
    
    # Servidor
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:8080",
    ]
    
    # Límites de archivos
    MAX_FILE_SIZE_MB: int = 10
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    MAX_BATCH_FILES: int = 10
    
    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 20
    BATCH_RATE_LIMIT_PER_MINUTE: int = 5
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    """Obtener configuración (cached)"""
    return Settings()

# Instancia global de settings
settings = get_settings()
