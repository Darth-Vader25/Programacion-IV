"""Instancia de Celery. KeyDB actúa como broker de mensajes (protocolo Redis).

Iniciar el worker desde la carpeta del proyecto, con el entorno virtual activo:
    celery -A celery_app worker --loglevel=info

En Windows, Celery no admite el pool por defecto. Usa:
    celery -A celery_app worker --loglevel=info --pool=solo
"""
from celery import Celery, Task

from config import Config

celery = Celery(
    "biblioteca",
    broker=Config.CELERY_BROKER_URL,
    include=["tareas_correo"],
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Panama",
    enable_utc=True,
    # No guardamos resultados: KeyDB solo se usa como broker, sin result backend.
    task_ignore_result=True,
    # La tarea se confirma al terminar. Si el worker se cae a mitad, la tarea vuelve a la cola.
    task_acks_late=True,
    # El worker reintenta la conexión al broker si KeyDB se inicia después.
    broker_connection_retry_on_startup=True,
)


class TareaConContextoFlask(Task):
    """Ejecuta cada tarea dentro de un contexto de aplicación Flask.

    Flask-Mail y render_template necesitan una aplicación activa. La importación de
    `app` se hace al ejecutar la tarea y no al cargar este módulo, porque app.py
    importa las tareas y una importación directa crearía un ciclo.
    """

    abstract = True

    def __call__(self, *args, **kwargs):
        from app import app  # importación diferida para evitar el ciclo

        with app.app_context():
            return super().__call__(*args, **kwargs)


celery.Task = TareaConContextoFlask
