"""Conexión a KeyDB usando redis-py.

KeyDB implementa el protocolo de Redis, por lo que el cliente de redis-py funciona sin cambios.
Las variables de conexión se leen del archivo .env (ver .env.example).
"""
import os

import redis
from dotenv import load_dotenv

load_dotenv()

KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
KEYDB_PORT = int(os.getenv("KEYDB_PORT", "6379"))
KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None  # cadena vacía = sin contraseña
KEYDB_DB = int(os.getenv("KEYDB_DB", "0"))
KEYDB_TIMEOUT = float(os.getenv("KEYDB_TIMEOUT", "5"))

_cliente = None


def cliente():
    """Devuelve el cliente de KeyDB (se crea una sola vez).

    decode_responses=True hace que las respuestas lleguen como str y no como bytes.
    """
    global _cliente
    if _cliente is None:
        _cliente = redis.Redis(
            host=KEYDB_HOST,
            port=KEYDB_PORT,
            password=KEYDB_PASSWORD,
            db=KEYDB_DB,
            socket_connect_timeout=KEYDB_TIMEOUT,
            socket_timeout=KEYDB_TIMEOUT,
            decode_responses=True,
        )
    return _cliente


def cerrar_conexion():
    """Cierra el cliente si está abierto."""
    global _cliente
    if _cliente is not None:
        _cliente.close()
        _cliente = None
