"""Validación de formularios en el cliente.

Usa las mismas reglas que la API. Sirve para mostrar el error junto al campo sin
hacer una petición. La API valida de nuevo, porque es quien decide.
"""
ESTADOS_LECTURA = ("Pendiente", "Leyendo", "Leído")
CAMPOS_LIBRO = ("titulo", "autor", "genero", "estado_lectura")
LONGITUD_MAXIMA = {"titulo": 200, "autor": 150, "genero": 100}


def validar_libro(datos):
    """Devuelve (valores_limpios, errores_por_campo)."""
    limpios, errores = {}, {}
    for campo in CAMPOS_LIBRO:
        valor = (datos.get(campo) or "").strip()

        if campo == "estado_lectura":
            if valor in ESTADOS_LECTURA:
                limpios[campo] = valor
            else:
                errores[campo] = f"Estado no válido. Usa uno de: {', '.join(ESTADOS_LECTURA)}."
            continue

        if not valor:
            errores[campo] = f"El campo '{campo}' no puede estar vacío."
        elif len(valor) > LONGITUD_MAXIMA[campo]:
            errores[campo] = f"El campo '{campo}' admite un máximo de {LONGITUD_MAXIMA[campo]} caracteres."
        else:
            limpios[campo] = valor
    return limpios, errores
