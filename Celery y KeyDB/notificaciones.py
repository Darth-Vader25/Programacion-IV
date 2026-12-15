"""Lado Flask del envío de correos: encola la tarea y responde de inmediato.

La petición HTTP no espera al servidor SMTP. Si el broker (KeyDB) no responde,
la operación sobre el libro ya se hizo; solo se devuelve un aviso para mostrar
en la interfaz.
"""
import logging

import redis
from kombu.exceptions import OperationalError

import models
from config import Config
from tareas_correo import enviar_notificacion_libro

logger = logging.getLogger(__name__)

ACCIONES_VALIDAS = ("agregado", "eliminado")
CAMPOS_CORREO = ("id", "titulo", "autor", "genero", "estado_lectura")
ERRORES_COLA = (OperationalError, redis.exceptions.RedisError, OSError)

# Un solo reintento rápido al publicar: la petición web no debe quedarse esperando
POLITICA_PUBLICACION = {"max_retries": 1, "interval_start": 0, "interval_step": 0.5, "interval_max": 1}


def encolar_notificacion(accion, libro):
    """Encola el correo de un libro.

    Devuelve None si la tarea quedó en cola, o un texto de aviso si no se pudo.
    """
    if accion not in ACCIONES_VALIDAS:
        raise ValueError(f"Acción de correo no válida: {accion}")

    if not Config.CORREO_NOTIFICACIONES:
        return (
            "El libro se guardó, pero no hay un correo de notificaciones configurado "
            "(CORREO_NOTIFICACIONES en .env)."
        )

    datos = {campo: libro[campo] for campo in CAMPOS_CORREO}
    datos["fecha"] = models.ahora_iso()

    try:
        enviar_notificacion_libro.apply_async(
            kwargs={
                "accion": accion,
                "libro": datos,
                "destinatario": Config.CORREO_NOTIFICACIONES,
            },
            retry=True,
            retry_policy=POLITICA_PUBLICACION,
        )
    except ERRORES_COLA as e:
        logger.warning("No se pudo encolar el correo '%s': %s", accion, e)
        return "El libro se guardó, pero no se pudo programar el correo porque KeyDB no responde."

    return None
