"""Operaciones CRUD y búsqueda sobre la colección 'libros' usando pymongo."""
import re
from contextlib import contextmanager

from pymongo import ReturnDocument
from pymongo.errors import (
    ConfigurationError,
    ConnectionFailure,
    DuplicateKeyError,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)

import database
import models
from models import DocumentoInvalido


class ErrorBaseDatos(Exception):
    """Error amigable para mostrar al usuario."""


@contextmanager
def operacion():
    """Traduce las excepciones de pymongo a mensajes comprensibles.

    El orden importa: DuplicateKeyError es subclase de OperationFailure,
    y ConnectionFailure/ServerSelectionTimeoutError se capturan antes que el resto.
    """
    try:
        yield
    except DuplicateKeyError as e:
        raise ErrorBaseDatos("Ya existe un libro con ese título y autor.") from e
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        raise ErrorBaseDatos(
            "No se pudo conectar con MongoDB. Verifica que el servicio esté activo "
            "y que MONGO_URI sea correcta."
        ) from e
    except ConfigurationError as e:
        raise ErrorBaseDatos(f"La cadena de conexión no es válida: {e}") from e
    except OperationFailure as e:
        if e.code == 18:  # código de autenticación fallida en MongoDB
            raise ErrorBaseDatos(
                "Autenticación fallida: revisa usuario y contraseña en MONGO_URI."
            ) from e
        raise ErrorBaseDatos(f"Error de MongoDB (código {e.code}): {e}") from e
    except PyMongoError as e:
        raise ErrorBaseDatos(f"Error inesperado de MongoDB: {e}") from e


def _convertir(documentos):
    """Separa los documentos válidos de los mal estructurados (no detiene la aplicación)."""
    libros, invalidos = [], []
    for doc in documentos:
        try:
            libros.append(models.documento_a_libro(doc))
        except DocumentoInvalido as e:
            invalidos.append(f"{doc.get('_id', '(sin _id)')}: {e}")
    return libros, invalidos


def verificar_conexion():
    """Comprueba la conexión y crea los índices. Se llama al iniciar la aplicación."""
    with operacion():
        database.cliente().admin.command("ping")
        database.preparar_indices()


def cerrar():
    database.cerrar_conexion()


def agregar_libro(titulo, autor, genero, estado):
    """Inserta un documento nuevo y devuelve su ID (ObjectId en texto)."""
    documento = models.nuevo_documento(titulo, autor, genero, estado)
    with operacion():
        resultado = database.coleccion().insert_one(documento)
    return str(resultado.inserted_id)


def listar_libros():
    """Devuelve (libros, invalidos)."""
    with operacion():
        documentos = list(database.coleccion().find().sort("_id", 1))
    return _convertir(documentos)


def obtener_libro(id_texto):
    """Devuelve el Libro o None si no existe."""
    oid = models.validar_id(id_texto)
    with operacion():
        doc = database.coleccion().find_one({"_id": oid})
    if doc is None:
        return None
    return models.documento_a_libro(doc)


def actualizar_libro(id_texto, titulo=None, autor=None, genero=None, estado=None):
    """Actualiza solo los campos recibidos (no vacíos). Devuelve el libro actualizado o None."""
    oid = models.validar_id(id_texto)

    cambios = {}
    for nombre, valor in (("titulo", titulo), ("autor", autor),
                          ("genero", genero), ("estado_lectura", estado)):
        if valor not in (None, ""):
            cambios[nombre] = models.validar_campo(nombre, valor)

    if not cambios:
        return obtener_libro(id_texto)

    cambios["actualizado_en"] = models.ahora()
    with operacion():
        doc = database.coleccion().find_one_and_update(
            {"_id": oid},
            {"$set": cambios},
            return_document=ReturnDocument.AFTER,
        )
    if doc is None:
        return None
    return models.documento_a_libro(doc)


def eliminar_libro(id_texto):
    """Devuelve True si se eliminó, False si no existía."""
    oid = models.validar_id(id_texto)
    with operacion():
        resultado = database.coleccion().delete_one({"_id": oid})
    return resultado.deleted_count == 1


def buscar_libros(criterio, texto):
    """criterio: 'titulo', 'autor' o 'genero'. Búsqueda parcial sin distinguir mayúsculas.

    Devuelve (libros, invalidos). Una lista vacía significa que no hubo resultados.
    """
    if criterio not in ("titulo", "autor", "genero"):
        raise DocumentoInvalido("Criterio de búsqueda no válido.")
    texto = (texto or "").strip()
    if not texto:
        raise DocumentoInvalido("El texto de búsqueda no puede estar vacío.")

    # re.escape evita que caracteres como '.' o '(' se interpreten como expresiones regulares
    filtro = {criterio: {"$regex": re.escape(texto), "$options": "i"}}
    with operacion():
        documentos = list(database.coleccion().find(filtro).sort("_id", 1))
    return _convertir(documentos)
