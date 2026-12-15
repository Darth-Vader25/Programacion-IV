"""Configuración del cliente Flask. Los valores se leen desde .env."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _entero(nombre, defecto):
    return int(os.getenv(nombre, str(defecto)))


def _flotante(nombre, defecto):
    return float(os.getenv(nombre, str(defecto)))


def _booleano(nombre, defecto):
    valor = os.getenv(nombre, "1" if defecto else "0")
    return valor.strip().lower() in ("1", "true", "yes", "si", "sí")


class Config:
    # --- Flask ---
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = _entero("FLASK_PORT", 5000)
    FLASK_DEBUG = _booleano("FLASK_DEBUG", False)

    # --- API REST ---
    API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5001").strip().rstrip("/")
    API_TOKEN = os.getenv("API_TOKEN") or None  # debe coincidir con el de la API
    API_TIMEOUT = _flotante("API_TIMEOUT", 10)

    @classmethod
    def validar(cls):
        """Comprueba los valores antes de arrancar. Lanza ValueError con un mensaje claro."""
        if not cls.API_BASE_URL.startswith(("http://", "https://")):
            raise ValueError("API_BASE_URL debe empezar con http:// o https://. Revisa el archivo .env.")
        if cls.API_TIMEOUT <= 0:
            raise ValueError("API_TIMEOUT debe ser mayor que 0.")
