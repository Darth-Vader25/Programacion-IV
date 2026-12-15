"""Modelo del artículo y sus reglas de validación.

Este módulo no sabe nada de SQLite ni de la terminal: solo define qué es un
artículo válido. Así las reglas se pueden probar por separado.
"""
import math
from dataclasses import dataclass
from typing import Optional

# Longitud máxima de cada campo de texto
LONGITUD_MAXIMA = {"nombre": 100, "categoria": 60, "descripcion": 300}


class ErrorValidacion(ValueError):
    """Dato que no cumple las reglas. El mensaje se muestra tal cual al usuario."""


@dataclass
class Articulo:
    """Un artículo del presupuesto. El 'id' lo asigna la base de datos."""

    nombre: str
    categoria: str
    cantidad: float
    precio_unitario: float
    descripcion: str = ""
    id: Optional[int] = None

    @property
    def total(self):
        """Costo total: cantidad por precio unitario, redondeado a centavos."""
        return round(self.cantidad * self.precio_unitario, 2)


# ---------- Validaciones de texto ----------

def validar_texto(valor, campo, obligatorio=True):
    """Quita espacios sobrantes y comprueba que el texto no esté vacío ni sea demasiado largo."""
    texto = (valor or "").strip()
    if not texto:
        if obligatorio:
            raise ErrorValidacion(f"El campo '{campo}' no puede estar vacío.")
        return ""
    limite = LONGITUD_MAXIMA[campo]
    if len(texto) > limite:
        raise ErrorValidacion(f"El campo '{campo}' admite un máximo de {limite} caracteres.")
    return texto


def validar_nombre(valor):
    return validar_texto(valor, "nombre")


def validar_categoria(valor):
    return validar_texto(valor, "categoria")


def validar_descripcion(valor):
    """La descripción es opcional: puede quedar vacía."""
    return validar_texto(valor, "descripcion", obligatorio=False)


def validar_busqueda(valor):
    """El texto a buscar no puede estar vacío."""
    texto = (valor or "").strip()
    if not texto:
        raise ErrorValidacion("El texto de búsqueda no puede estar vacío.")
    return texto


# ---------- Validaciones numéricas ----------

def _numero(valor, campo):
    """Convierte el texto a número. Acepta punto o coma como separador decimal.

    Nota: no uses separador de miles. '1,000' se interpreta como 1.0.
    """
    texto = (valor or "").strip().replace(",", ".")
    if not texto:
        raise ErrorValidacion(f"'{campo}' no puede estar vacío.")
    try:
        numero = float(texto)
    except ValueError:
        raise ErrorValidacion(
            f"'{campo}' debe ser un número (ejemplos: 12, 0.50 o 0,50)."
        ) from None
    # Rechaza 'nan' e 'inf', que float() acepta pero no son cantidades válidas
    if not math.isfinite(numero):
        raise ErrorValidacion(f"'{campo}' debe ser un número válido.")
    return numero


def validar_cantidad(valor):
    cantidad = _numero(valor, "cantidad")
    if cantidad <= 0:
        raise ErrorValidacion("La cantidad debe ser mayor que 0.")
    return cantidad


def validar_precio(valor):
    precio = _numero(valor, "precio unitario")
    if precio < 0:
        raise ErrorValidacion("El precio unitario no puede ser negativo.")
    return precio


def validar_id(valor):
    """Un ID es un entero positivo."""
    texto = (valor or "").strip()
    if not texto.isdecimal() or int(texto) < 1:
        raise ErrorValidacion("El ID debe ser un número entero positivo.")
    return int(texto)
