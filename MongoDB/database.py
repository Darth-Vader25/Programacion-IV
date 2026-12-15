"""Configuración de la conexión a MongoDB con pymongo."""
import os

from pymongo import ASCENDING, MongoClient
from pymongo.collation import Collation

# Cadena de conexión. Local por defecto; para MongoDB Atlas usa la variable MONGO_URI.
# Local:  mongodb://localhost:27017
# Atlas:  mongodb+srv://usuario:contraseña@cluster.xxxxx.mongodb.net/
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "biblioteca")
MONGO_COLECCION = os.getenv("MONGO_COLECCION", "libros")
MONGO_TIMEOUT_MS = int(os.getenv("MONGO_TIMEOUT_MS", "5000"))

# Collation sin distinguir mayúsculas (strength=2), equivalente al utf8mb4_unicode_ci
# del proyecto anterior. Así "El Quijote" y "el quijote" cuentan como el mismo libro.
COLLATION_ES = Collation(locale="es", strength=2)

_cliente = None


def cliente():
    """Devuelve el cliente de MongoDB (se crea una sola vez)."""
    global _cliente
    if _cliente is None:
        _cliente = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=MONGO_TIMEOUT_MS,
            appname="biblioteca-personal",
        )
    return _cliente


def coleccion():
    """Devuelve la colección 'libros' de la base de datos configurada."""
    return cliente()[MONGO_DB][MONGO_COLECCION]


def preparar_indices():
    """Crea los índices. Son equivalentes a la restricción UNIQUE y a los índices de SQL."""
    col = coleccion()
    col.create_index(
        [("titulo", ASCENDING), ("autor", ASCENDING)],
        name="uq_titulo_autor",
        unique=True,
        collation=COLLATION_ES,
    )
    col.create_index([("titulo", ASCENDING)], name="ix_titulo")
    col.create_index([("autor", ASCENDING)], name="ix_autor")
    col.create_index([("genero", ASCENDING)], name="ix_genero")


def cerrar_conexion():
    """Cierra el cliente de MongoDB si está abierto."""
    global _cliente
    if _cliente is not None:
        _cliente.close()
        _cliente = None
