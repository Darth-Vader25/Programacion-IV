"""Configuración de la API. Los valores se leen desde el archivo .env."""
import os

from dotenv import load_dotenv

load_dotenv()


def _entero(nombre, defecto):
    return int(os.getenv(nombre, str(defecto)))


def _flotante(nombre, defecto):
    return float(os.getenv(nombre, str(defecto)))


class Config:
    # --- Servidor de la API ---
    API_HOST = os.getenv("API_HOST", "127.0.0.1")
    API_PORT = _entero("API_PORT", 5001)
    API_DEBUG = os.getenv("API_DEBUG", "0") == "1"

    # Token opcional. Si se define, las rutas de /books exigen el encabezado
    # 'Authorization: Bearer <token>'. /health no lo exige.
    API_TOKEN = os.getenv("API_TOKEN") or None

    # --- KeyDB: almacenamiento de los libros ---
    KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
    KEYDB_PORT = _entero("KEYDB_PORT", 6379)
    KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None
    KEYDB_DB = _entero("KEYDB_DB", 0)
    KEYDB_TIMEOUT = _flotante("KEYDB_TIMEOUT", 5)
