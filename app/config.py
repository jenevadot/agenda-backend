"""
Configuracion de la aplicacion usando pydantic-settings.
Carga variables de entorno desde archivo .env
"""
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Configuracion central de la aplicacion"""

    # Database
    DATABASE_URL: str

    # JWT
    JWT_CLAVE_SECRETA: str
    JWT_ALGORITMO: str = "HS256"
    JWT_HORAS_EXPIRACION: int = 24

    # Application
    DEBUG: bool = False
    ENTORNO: str = "development"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Retorna lista de origenes CORS desde string separado por comas"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


configuracion = Configuracion()
