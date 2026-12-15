"""Aplicación web de la biblioteca personal (Flask + Jinja2 + KeyDB).

Reparto de responsabilidades:
    - app.py (este archivo): rutas. Lee la petición, valida, llama a crud.py
      y entrega datos a una plantilla. No contiene HTML.
    - templates/: presentación con Jinja2 (herencia, bucles, condicionales, macros).
    - crud.py y models.py: lógica de datos sobre KeyDB.
    - config.py: configuración leída desde .env.
"""
from flask import Flask, flash, redirect, render_template, request, url_for
from jinja2 import StrictUndefined

import crud
import models
from config import Config
from crud import ErrorBaseDatos
from models import DocumentoInvalido, ESTADOS_LECTURA

app = Flask(__name__)
app.config.from_object(Config)

# Configuración del motor Jinja2
app.jinja_env.trim_blocks = True     # quita el salto de línea que sigue a una etiqueta {% %}
app.jinja_env.lstrip_blocks = True   # quita la sangría que va antes de una etiqueta {% %}
if Config.FLASK_DEBUG:
    # En desarrollo, una variable mal escrita en una plantilla produce error
    # en vez de mostrarse vacía sin avisar.
    app.jinja_env.undefined = StrictUndefined

CAMPOS_FORMULARIO = ("titulo", "autor", "genero", "estado_lectura")
CRITERIOS = {"titulo": "Título", "autor": "Autor", "genero": "Género"}
ERRORES_APP = (ErrorBaseDatos, DocumentoInvalido)


def _datos_formulario():
    """Lee los campos del formulario sin espacios sobrantes."""
    return {campo: request.form.get(campo, "").strip() for campo in CAMPOS_FORMULARIO}


def _validar(datos):
    """Valida cada campo. Devuelve (valores_limpios, errores_por_campo)."""
    limpios, errores = {}, {}
    for campo in CAMPOS_FORMULARIO:
        try:
            limpios[campo] = models.validar_campo(campo, datos[campo])
        except DocumentoInvalido as e:
            errores[campo] = str(e)
    return limpios, errores


@app.route("/")
def inicio():
    return redirect(url_for("listar"))


@app.route("/libros")
def listar():
    cargado = False
    libros, invalidos = [], []
    try:
        libros, invalidos = crud.listar_libros()
        cargado = True
    except ERRORES_APP as e:
        flash(str(e), "danger")

    return render_template(
        "listado.html",
        libros=libros,
        invalidos=invalidos,
        cargado=cargado,
    )


@app.route("/libros/buscar")
def buscar():
    criterio = request.args.get("criterio", "titulo")
    texto = request.args.get("texto", "").strip()
    buscado = bool(texto)

    resultados, invalidos = [], []
    if buscado:
        try:
            resultados, invalidos = crud.buscar_libros(criterio, texto)
        except ERRORES_APP as e:
            flash(str(e), "danger")

    return render_template(
        "buscar.html",
        criterio=criterio,
        texto=texto,
        buscado=buscado,
        resultados=resultados,
        invalidos=invalidos,
        criterios=CRITERIOS,
    )


@app.route("/libros/nuevo", methods=["GET", "POST"])
def agregar():
    valores = {campo: "" for campo in CAMPOS_FORMULARIO}
    errores = {}

    if request.method == "POST":
        valores = _datos_formulario()
        limpios, errores = _validar(valores)
        if not errores:
            try:
                crud.agregar_libro(
                    limpios["titulo"],
                    limpios["autor"],
                    limpios["genero"],
                    limpios["estado_lectura"],
                )
            except ERRORES_APP as e:
                flash(str(e), "danger")
            else:
                flash(f"Libro «{limpios['titulo']}» agregado correctamente.", "success")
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
        libro = crud.obtener_libro(str(libro_id))
    except ERRORES_APP as e:
        flash(str(e), "danger")
        return redirect(url_for("listar"))

    if libro is None:
        flash("No existe un libro con ese ID.", "warning")
        return redirect(url_for("listar"))

    if request.method == "POST":
        valores = _datos_formulario()
        limpios, errores = _validar(valores)
        if not errores:
            try:
                actualizado = crud.actualizar_libro(
                    str(libro_id),
                    titulo=limpios["titulo"],
                    autor=limpios["autor"],
                    genero=limpios["genero"],
                    estado=limpios["estado_lectura"],
                )
            except ERRORES_APP as e:
                flash(str(e), "danger")
            else:
                if actualizado is None:
                    flash("El libro ya no existe.", "warning")
                else:
                    flash("Libro actualizado correctamente.", "success")
                return redirect(url_for("listar"))
    else:
        # GET: los campos llegan cargados con los datos actuales del libro
        valores = {
            "titulo": libro.titulo,
            "autor": libro.autor,
            "genero": libro.genero,
            "estado_lectura": libro.estado_lectura,
        }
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
    """GET muestra la página de confirmación; POST elimina el libro."""
    try:
        libro = crud.obtener_libro(str(libro_id))
        if libro is None:
            flash("No existe un libro con ese ID.", "warning")
            return redirect(url_for("listar"))

        if request.method == "GET":
            return render_template("eliminar.html", libro=libro)

        crud.eliminar_libro(str(libro_id))
        flash(f"Libro «{libro.titulo}» eliminado.", "success")
    except ERRORES_APP as e:
        flash(str(e), "danger")
    return redirect(url_for("listar"))


@app.errorhandler(404)
def no_encontrado(_error):
    return render_template(
        "error.html", codigo=404, mensaje="La página que buscas no existe."
    ), 404


if __name__ == "__main__":
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
    )
