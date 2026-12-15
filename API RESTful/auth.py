"""Autenticación opcional con token Bearer.

Si API_TOKEN está vacío en .env, la API no pide autenticación (útil para desarrollo).
Si tiene valor, cada petición a /books debe incluir:
    Authorization: Bearer <token>
"""
import hmac
from functools import wraps

from flask import current_app, request

from errores import ErrorAPI

PREFIJO = "Bearer "


def requiere_token(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        token_esperado = current_app.config.get("API_TOKEN")
        if token_esperado:
            encabezado = request.headers.get("Authorization", "")
            if not encabezado.startswith(PREFIJO):
                raise ErrorAPI(401, "Falta el encabezado Authorization: Bearer <token>.")
            token = encabezado[len(PREFIJO):].strip()
            # compare_digest evita filtrar el token por diferencias de tiempo
            if not hmac.compare_digest(token, token_esperado):
                raise ErrorAPI(401, "El token no es válido.")
        return vista(*args, **kwargs)

    return envoltura
