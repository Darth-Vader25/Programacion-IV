"""Esquema de los documentos de la colección 'libros' y sus validaciones.

En MongoDB no existe un esquema obligatorio: cualquier documento se puede insertar.
Por eso la aplicación valida tanto los datos que escribe como los que lee.

Ejemplo de documento:
{
    "_id": ObjectId("6650a1b2c3d4e5f607182930"),
    "titulo": "Cien años de soledad",
    "autor": "Gabriel García Márquez",
    "genero": "Realismo mágico",
    "estado_lectura": "Leído",
    "creado_en": ISODate("2026-05-20T14:03:00Z"),
    "actualizado_en": ISODate("2026-05-22T09:15:00Z")
}
"""
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from bson import ObjectId

ESTADOS_LECTURA = ("Pendiente", "Leyendo", "Leído")
LONGITUD_MAXIMA = {"titulo": 200, "autor": 150, "genero": 100}
CAMPOS_LIBRO = ("titulo", "autor", "genero", "estado_lectura")
_PATRON_OBJECT_ID = re.compile(r"[0-9a-fA-F]{24}")


class DocumentoInvalido(ValueError):
    """Dato de entrada o documento con una estructura incorrecta."""


@dataclass
class Libro:
    """Representación en Python de un documento de la colección."""
    id: str
    titulo: str
    autor: str
    genero: str
    estado_lectura: str


def ahora():
    return datetime.now(timezone.utc)


def validar_id(texto):
    """Convierte el ID escrito por el usuario en ObjectId. Lanza DocumentoInvalido si no es válido."""
    if not isinstance(texto, str) or not _PATRON_OBJECT_ID.fullmatch(texto.strip()):
        raise DocumentoInvalido(
            "El ID debe tener 24 caracteres hexadecimales (ej. 6650a1b2c3d4e5f607182930)."
        )
    return ObjectId(texto.strip())


def validar_campo(nombre, valor):
    """Valida un campo del libro y devuelve su valor limpio."""
    if isinstance(valor, str):
        valor = valor.strip()

    if nombre == "estado_lectura":
        if valor not in ESTADOS_LECTURA:
            raise DocumentoInvalido(
                f"Estado no válido. Usa uno de: {', '.join(ESTADOS_LECTURA)}."
            )
        return valor

    if nombre not in LONGITUD_MAXIMA:
        raise DocumentoInvalido(f"Campo desconocido: '{nombre}'.")
    if not isinstance(valor, str):
        raise DocumentoInvalido(f"El campo '{nombre}' debe ser texto.")
    if not valor:
        raise DocumentoInvalido(f"El campo '{nombre}' no puede estar vacío.")
    if len(valor) > LONGITUD_MAXIMA[nombre]:
        raise DocumentoInvalido(
            f"El campo '{nombre}' admite un máximo de {LONGITUD_MAXIMA[nombre]} caracteres."
        )
    return valor


def nuevo_documento(titulo, autor, genero, estado):
    """Construye el documento JSON para insertar un libro nuevo."""
    fecha = ahora()
    documento = {
        "titulo": validar_campo("titulo", titulo),
        "autor": validar_campo("autor", autor),
        "genero": validar_campo("genero", genero),
        "estado_lectura": validar_campo("estado_lectura", estado),
        "creado_en": fecha,
        "actualizado_en": fecha,
    }
    return documento


def documento_a_libro(doc):
    """Convierte un documento leído de MongoDB en Libro. Lanza DocumentoInvalido si está mal formado."""
    if not isinstance(doc, dict):
        raise DocumentoInvalido("El registro no es un documento JSON válido.")

    faltantes = [c for c in ("_id",) + CAMPOS_LIBRO if c not in doc]
    if faltantes:
        raise DocumentoInvalido(f"Faltan campos obligatorios: {', '.join(faltantes)}.")
    if not isinstance(doc["_id"], ObjectId):
        raise DocumentoInvalido("El campo _id debe ser un ObjectId.")

    campos = {c: validar_campo(c, doc[c]) for c in CAMPOS_LIBRO}
    return Libro(id=str(doc["_id"]), **campos)
