"""Configuración del proyecto.

Todos los valores sensibles o que cambian entre equipos se leen del archivo .env.
app.py carga esta clase con app.config.from_object(Config).
"""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _entero(nombre, defecto):
    return int(os.getenv(nombre, str(defecto)))


def _flotante(nombre, defecto):
    return float(os.getenv(nombre, str(defecto)))


class Config:
    # --- Flask ---
    # Si no se define, se genera una clave temporal: las sesiones se pierden al reiniciar.
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = _entero("FLASK_PORT", 5000)
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    # --- KeyDB ---
    KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
    KEYDB_PORT = _entero("KEYDB_PORT", 6379)
    KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None  # cadena vacía = sin contraseña
    KEYDB_DB = _entero("KEYDB_DB", 0)
    KEYDB_TIMEOUT = _flotante("KEYDB_TIMEOUT", 5)
