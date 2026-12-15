"""Conexión a KeyDB con redis-py.

El cliente se crea una vez y se reutiliza. redis-py mantiene un pool de conexiones
que es seguro para varios hilos, por lo que Flask puede atender peticiones en paralelo.
"""
import redis

from config import Config

_cliente = None


def cliente():
    """Devuelve el cliente de KeyDB (se crea la primera vez que se necesita)."""
    global _cliente
    if _cliente is None:
        _cliente = redis.Redis(
            host=Config.KEYDB_HOST,
            port=Config.KEYDB_PORT,
            password=Config.KEYDB_PASSWORD,
            db=Config.KEYDB_DB,
            socket_connect_timeout=Config.KEYDB_TIMEOUT,
            socket_timeout=Config.KEYDB_TIMEOUT,
            decode_responses=True,
        )
    return _cliente


def cerrar_conexion():
    global _cliente
    if _cliente is not None:
        _cliente.close()
        _cliente = None
