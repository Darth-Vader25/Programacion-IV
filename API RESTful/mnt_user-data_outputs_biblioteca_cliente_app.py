"""Aplicación web cliente de la biblioteca.

No guarda datos. Cada operación se hace con una petición HTTP a la API REST
(cliente_api.py) y las plantillas Jinja2 se llenan con las respuestas.

Ejecución de desarrollo:
    python app.py

Ejecución en producción (desde la carpeta del proyecto):
    gunicorn -w 4 -b 127.0.0.1:8000 app:app
"""
from flask import Flask, flash, redirect, render_template, request, url_for
from jinja2 import StrictUndefined

from cliente_api import ClienteBiblioteca, ErrorAPI, ErrorSolicitud
from config import Config
from validaciones import CAMPOS_LIBRO, ESTADOS_LECTURA, validar_libro

Config.validar()

app = Flask(__name__)
app.config.from_object(Config)

app.jinja_env.trim_blocks = True
app.jinja_env.lstrip_blocks = True
if Config.FLASK_DEBUG:
    app.jinja_env.undefined = StrictUndefined

api = ClienteBiblioteca(Config.API_BASE_URL, token=Config.API_TOKEN, tiempo_espera=Config.API_TIMEOUT)

CRITERIOS = {"titulo": "Título", "autor": "Autor", "genero": "Género"}


def _datos_formulario():
    return {campo: request.form.get(campo, "").strip() for campo in CAMPOS_LIBRO}


def _categoria(error):
    """Los 4xx son problemas de la petición (advertencia); lo demás, fallos (error)."""
    return "warning" if isinstance(error, ErrorSolicitud) else "danger"


@app.route("/")
def inicio():
    return redirect(url_for("listar"))


@app.route("/libros")
def listar():
    try:
        libros, avisos = api.listar()
    except ErrorAPI as e:
        flash(e.mensaje, _categoria(e))
        return render_template("listado.html", libros=[], invalidos=[], cargado=False)
    return render_template("listado.html", libros=libros, invalidos=avisos, cargado=True)


@app.route("/libros/buscar")
def buscar():
    criterio = request.args.get("criterio", "titulo")
    texto = request.args.get("texto", "").strip()
    buscado = bool(texto)

    resultados, avisos = [], []
    if buscado:
        try:
            resultados, avisos = api.listar(criterio, texto)
        except ErrorAPI as e:
            flash(e.mensaje, _categoria(e))

    return render_template(
        "buscar.html",
        criterio=criterio,
        texto=texto,
        buscado=buscado,
        resultados=resultados,
        invalidos=avisos,
        criterios=CRITERIOS,
    )


@app.route("/libros/nuevo", methods=["GET", "POST"])
def agregar():
    valores = {campo: "" for campo in CAMPOS_LIBRO}
    errores = {}

    if request.method == "POST":
        valores = _datos_formulario()
        limpios, errores = validar_libro(valores)
        if not errores:
            try:
                nuevo = api.crear(limpios)
            except ErrorAPI as e:
                flash(e.mensaje, _categoria(e))
                errores = dict(e.campos)
            else:
                flash(f"Libro «{nuevo['titulo']}» agregado correctamente.", "success")
                return redirect(url_for("listar"))

    return render_template(
        "agregar.html",
        valores=valores,
        errores=errores,
        estados=ESTADOS_LECTURA,
        action=url_for("agregar"),
        boton="Guardar libro",
    )


@app.route("/libros/<int:libro_id>/editar", methods=["GET", "POST"])
def editar(libro_id):
    try:
        libro = api.obtener(libro_id)
    except ErrorAPI as e:
        flash(e.mensaje, _categoria(e))
        return redirect(url_for("listar"))

    if request.method == "POST":
        valores = _datos_formulario()
        limpios, errores = validar_libro(valores)
        if not errores:
            try:
                api.actualizar(libro_id, limpios)
            except ErrorAPI as e:
                flash(e.mensaje, _categoria(e))
                errores = dict(e.campos)
            else:
                flash("Libro actualizado correctamente.", "success")
                return redirect(url_for("listar"))
    else:
        valores = {campo: libro[campo] for campo in CAMPOS_LIBRO}
        errores = {}

    return render_template(
        "editar.html",
        libro=libro,
        valores=valores,
        errores=errores,
        estados=ESTADOS_LECTURA,
        action=url_for("editar", libro_id=libro_id),
        boton="Guardar cambios",
    )


@app.route("/libros/<int:libro_id>/eliminar", methods=["GET", "POST"])
def eliminar(libro_id):
    """GET muestra la confirmación; POST pide a la API que elimine el libro."""
    try:
        libro = api.obtener(libro_id)
    except ErrorAPI as e:
        flash(e.mensaje, _categoria(e))
        return redirect(url_for("listar"))

    if request.method == "GET":
        return render_template("eliminar.html", libro=libro)

    try:
        api.eliminar(libro_id)
    except ErrorAPI as e:
        flash(e.mensaje, _categoria(e))
        return redirect(url_for("listar"))

    flash(f"Libro «{libro['titulo']}» eliminado.", "success")
    return redirect(url_for("listar"))


@app.errorhandler(404)
def no_encontrado(_error):
    return render_template(
        "error.html", codigo=404, mensaje="La página que buscas no existe."
    ), 404


if __name__ == "__main__":
    app.run(host=Config.FLASK_HOST, port=Config.FLASK_PORT, debug=Config.FLASK_DEBUG)
