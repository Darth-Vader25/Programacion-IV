"""Configuración del proyecto. Todos los valores se leen desde .env.

app.py carga esta clase con app.config.from_object(Config). Flask-Mail lee las
claves MAIL_* de app.config; el worker de Celery usa la misma configuración
porque importa la aplicación Flask al ejecutar cada tarea.
"""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()

VALORES_VERDADEROS = ("1", "true", "yes", "si", "sí")


def _entero(nombre, defecto):
    return int(os.getenv(nombre, str(defecto)))


def _flotante(nombre, defecto):
    return float(os.getenv(nombre, str(defecto)))


def _booleano(nombre, defecto):
    valor = os.getenv(nombre, "1" if defecto else "0")
    return valor.strip().lower() in VALORES_VERDADEROS


class Config:
    # --- Flask ---
    # Si no se define, se genera una clave temporal: las sesiones se pierden al reiniciar.
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = _entero("FLASK_PORT", 5000)
    FLASK_DEBUG = _booleano("FLASK_DEBUG", False)

    # --- KeyDB: almacenamiento de los libros ---
    KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
    KEYDB_PORT = _entero("KEYDB_PORT", 6379)
    KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None
    KEYDB_DB = _entero("KEYDB_DB", 0)
    KEYDB_TIMEOUT = _flotante("KEYDB_TIMEOUT", 5)

    # --- Celery: KeyDB como broker de mensajes ---
    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")

    # --- Correo (Flask-Mail) ---
    MAIL_SERVER = os.getenv("MAIL_SERVER", "localhost")
    MAIL_PORT = _entero("MAIL_PORT", 587)
    MAIL_USE_TLS = _booleano("MAIL_USE_TLS", True)
    MAIL_USE_SSL = _booleano("MAIL_USE_SSL", False)
    MAIL_USERNAME = os.getenv("MAIL_USERNAME") or None
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD") or None
    MAIL_DEFAULT_SENDER = (
        os.getenv("MAIL_DEFAULT_SENDER") or os.getenv("MAIL_USERNAME") or "biblioteca@localhost"
    )
    MAIL_SUPPRESS_SEND = _booleano("MAIL_SUPPRESS_SEND", False)

    # Destinatario de los correos de confirmación (la app no tiene usuarios)
    CORREO_NOTIFICACIONES = os.getenv("CORREO_NOTIFICACIONES") or None
