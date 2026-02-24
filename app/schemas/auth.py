"""
Schemas Pydantic para autenticación de usuarios.
Incluye validaciones de registro, login y respuestas de token.
"""
import re
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class UsuarioRegistrar(BaseModel):
    """Schema para registro de nuevos usuarios."""

    email: EmailStr = Field(
        ...,
        description="Email del usuario (formato RFC 5322)",
        examples=["usuario@ejemplo.com"]
    )
    contrasena: str = Field(
        ...,
        min_length=8,
        description="Contraseña (mínimo 8 caracteres, debe incluir mayúscula, minúscula y número)",
        examples=["MiPassword123"]
    )
    nombre_completo: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Nombre completo del usuario",
        examples=["Juan Pérez García"]
    )
    telefono: str = Field(
        ...,
        pattern=r'^9\d{8}$',
        description="Teléfono peruano (9 dígitos comenzando con 9)",
        examples=["987654321"]
    )

    @field_validator('contrasena')
    @classmethod
    def validar_fortaleza_contrasena(cls, v: str) -> str:
        """Valida que la contraseña tenga mayúscula, minúscula y número."""
        if not re.search(r'[A-Z]', v):
            raise ValueError('La contraseña debe contener al menos una mayúscula')
        if not re.search(r'[a-z]', v):
            raise ValueError('La contraseña debe contener al menos una minúscula')
        if not re.search(r'\d', v):
            raise ValueError('La contraseña debe contener al menos un número')
        return v

    @field_validator('nombre_completo')
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        """Valida y normaliza el nombre completo."""
        v = v.strip()
        if len(v) < 2:
            raise ValueError('El nombre debe tener al menos 2 caracteres')
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "usuario@ejemplo.com",
                "contrasena": "MiPassword123",
                "nombre_completo": "Juan Pérez García",
                "telefono": "987654321"
            }
        }
    }


class UsuarioLogin(BaseModel):
    """Schema para inicio de sesión."""

    email: EmailStr = Field(
        ...,
        description="Email del usuario",
        examples=["usuario@ejemplo.com"]
    )
    contrasena: str = Field(
        ...,
        description="Contraseña del usuario",
        examples=["MiPassword123"]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "usuario@ejemplo.com",
                "contrasena": "MiPassword123"
            }
        }
    }


class TokenRespuesta(BaseModel):
    """Schema para respuesta con token JWT."""

    access_token: str = Field(
        ...,
        description="Token JWT para autenticación",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )
    token_type: str = Field(
        default="bearer",
        description="Tipo de token (siempre 'bearer')"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
            }
        }
    }


class UsuarioEnToken(BaseModel):
    """Datos del usuario extraídos del token JWT."""

    id: UUID = Field(
        ...,
        description="ID único del usuario"
    )
    email: str = Field(
        ...,
        description="Email del usuario"
    )
    rol: str = Field(
        ...,
        description="Rol del usuario (cliente o dueno_negocio)"
    )


class UsuarioRespuesta(BaseModel):
    """Schema para respuesta con datos de usuario (sin contraseña)."""

    id: UUID = Field(
        ...,
        description="ID único del usuario"
    )
    email: str = Field(
        ...,
        description="Email del usuario"
    )
    nombre_completo: str = Field(
        ...,
        description="Nombre completo del usuario"
    )
    telefono: str = Field(
        ...,
        description="Teléfono del usuario"
    )
    rol: str = Field(
        ...,
        description="Rol del usuario"
    )
    creado_en: datetime = Field(
        ...,
        description="Fecha de registro"
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "usuario@ejemplo.com",
                "nombre_completo": "Juan Pérez García",
                "telefono": "987654321",
                "rol": "cliente",
                "creado_en": "2026-02-06T10:30:00-05:00"
            }
        }
    }


class LoginRespuesta(BaseModel):
    """Schema para respuesta de login con usuario y token."""

    usuario: UsuarioRespuesta = Field(
        ...,
        description="Datos del usuario autenticado"
    )
    token: str = Field(
        ...,
        description="Token JWT para autenticación",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "usuario": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "email": "usuario@ejemplo.com",
                    "nombre_completo": "Juan Pérez García",
                    "telefono": "987654321",
                    "rol": "cliente",
                    "creado_en": "2026-02-06T10:30:00-05:00"
                },
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }
    }

