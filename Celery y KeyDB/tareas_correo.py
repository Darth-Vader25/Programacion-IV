"""Tareas asíncronas de Celery para el envío de correos.

Este módulo no conoce las rutas de Flask. Recibe solo datos simples (texto y
diccionarios que pueden convertirse a JSON), renderiza las plantillas de correo
y envía el mensaje con Flask-Mail.
"""
from celery.utils.log import get_task_logger
from flask import render_template
from flask_mail import Message
from smtplib import SMTPAuthenticationError, SMTPConnectError, SMTPServerDisconnected

from celery_app import celery
from extensiones import mail

logger = get_task_logger(__name__)

ASUNTOS = {
    "agregado": "Libro agregado: {titulo}",
    "eliminado": "Libro eliminado: {titulo}",
}


@celery.task(
    bind=True,
    name="tareas_correo.enviar_notificacion_libro",
    # Reintenta solo fallos temporales de red. Un error de autenticación no se reintenta.
    autoretry_for=(OSError, SMTPConnectError, SMTPServerDisconnected),
    max_retries=3,
    retry_backoff=True,      # espera cada vez más: 1 s, 2 s, 4 s...
    retry_backoff_max=60,
    retry_jitter=True,
)
def enviar_notificacion_libro(self, accion, libro, destinatario):
    """Envía el correo de confirmación de un libro agregado o eliminado.

    accion:       'agregado' o 'eliminado'
    libro:        diccionario con id, titulo, autor, genero, estado_lectura y fecha
    destinatario: dirección que recibe el correo
    """
    if accion not in ASUNTOS:
        # Error permanente: no tiene sentido reintentarlo
        raise ValueError(f"Acción de correo no válida: {accion}")

    contexto = {"accion": accion, "libro": libro}
    mensaje = Message(
        subject=ASUNTOS[accion].format(titulo=libro["titulo"]),
        recipients=[destinatario],
        # Los dos formatos: texto plano para clientes simples y HTML para el resto
        body=render_template("correos/notificacion.txt", **contexto),
        html=render_template("correos/notificacion.html", **contexto),
    )

    try:
        mail.send(mensaje)
    except SMTPAuthenticationError:
        logger.error("Autenticación SMTP fallida. Revisa MAIL_USERNAME y MAIL_PASSWORD.")
        raise

    logger.info("Correo '%s' enviado a %s (libro %s)", accion, destinatario, libro["id"])
