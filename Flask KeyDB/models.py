"""Esquema de cada libro, validaciones y serialización a JSON.

Estructura de claves en KeyDB:
    libro:<id>                 -> cadena con el objeto JSON del libro (SET / GET / DEL)
    libros:contador            -> contador entero para generar IDs (INCR)
    unico:<titulo>|<autor>     -> ID del libro que usa ese título y autor (evita duplicados)

Ejemplo de valor de la clave libro:1:
{"id": 1, "titulo": "El principito", "autor": "Antoine de Saint-Exupéry",
 "genero": "Infantil", "estado_lectura": "Leído",
 "creado_en": "2026-05-20T14:03:00+00:00", "actualizado_en": "2026-05-20T14:03:00+00:00"}
"""
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

ESTADOS_LECTURA = ("Pendiente", "Leyendo", "Leído")
LONGITUD_MAXIMA = {"titulo": 200, "autor": 150, "genero": 100}
CAMPOS_LIBRO = ("titulo", "autor", "genero", "estado_lectura")
CAMPOS_FECHA = ("creado_en", "actualizado_en")

PREFIJO_LIBRO = "libro:"
PREFIJO_UNICO = "unico:"
CLAVE_CONTADOR = "libros:contador"

_PATRON_ID = re.compile(r"[1-9]\d*")
_PATRON_CLAVE_LIBRO = re.compile(r"libro:[1-9]\d*")


class DocumentoInvalido(ValueError):
    """Dato de entrada o valor almacenado con una estructura incorrecta."""


@dataclass
class Libro:
    id: int
    titulo: str
    autor: str
    genero: str
    estado_lectura: str
    creado_en: str
    actualizado_en: str


def ahora_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalizar(texto):
    """Minúsculas y espacios simples. Se usa para comparar títulos y autores."""
    return " ".join(texto.lower().split())


def clave_libro(libro_id):
    return f"{PREFIJO_LIBRO}{libro_id}"


def clave_unica(titulo, autor):
    return f"{PREFIJO_UNICO}{normalizar(titulo)}|{normalizar(autor)}"


def es_clave_libro(clave):
    """True para 'libro:<número>'. Descarta otras claves que empiecen igual (p. ej. 'libros:contador')."""
    return _PATRON_CLAVE_LIBRO.fullmatch(clave) is not None


def validar_id(texto):
    """Convierte el ID escrito por el usuario en entero. Lanza DocumentoInvalido si no es válido."""
    limpio = texto.strip() if isinstance(texto, str) else ""
    if not _PATRON_ID.fullmatch(limpio):
        raise DocumentoInvalido("El ID debe ser un número entero positivo.")
    return int(limpio)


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


def nuevo_libro(libro_id, titulo, autor, genero, estado):
    """Construye el objeto Libro validado para guardarlo por primera vez."""
    fecha = ahora_iso()
    return Libro(
        id=libro_id,
        titulo=validar_campo("titulo", titulo),
        autor=validar_campo("autor", autor),
        genero=validar_campo("genero", genero),
        estado_lectura=validar_campo("estado_lectura", estado),
        creado_en=fecha,
        actualizado_en=fecha,
    )


def libro_a_json(libro):
    """Serializa el libro a una cadena JSON para guardarla con SET."""
    return json.dumps(asdict(libro), ensure_ascii=False)


def json_a_libro(texto, clave):
    """Deserializa y valida el valor de una clave. Lanza DocumentoInvalido si está mal formado."""
    try:
        datos = json.loads(texto)
    except (json.JSONDecodeError, TypeError) as e:
        raise DocumentoInvalido("el valor almacenado no es JSON válido") from e

    if not isinstance(datos, dict):
        raise DocumentoInvalido("el JSON debe ser un objeto con los datos del libro")

    faltantes = [c for c in ("id",) + CAMPOS_LIBRO + CAMPOS_FECHA if c not in datos]
    if faltantes:
        raise DocumentoInvalido(f"faltan campos obligatorios: {', '.join(faltantes)}")

    if not isinstance(datos["id"], int) or isinstance(datos["id"], bool):
        raise DocumentoInvalido("el campo 'id' debe ser un entero")
    if clave_libro(datos["id"]) != clave:
        raise DocumentoInvalido(f"el id {datos['id']} no coincide con la clave {clave}")

    campos = {c: validar_campo(c, datos[c]) for c in CAMPOS_LIBRO}
    return Libro(
        id=datos["id"],
        creado_en=str(datos["creado_en"]),
        actualizado_en=str(datos["actualizado_en"]),
        **campos,
    )
