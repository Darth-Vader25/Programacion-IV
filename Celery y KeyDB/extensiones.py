"""Extensiones de Flask. app.py las inicializa con la aplicación.

Vivir en un módulo propio permite importarlas desde las tareas de Celery
sin importar app.py y sin crear importaciones circulares.
"""
from flask_mail import Mail

mail = Mail()
