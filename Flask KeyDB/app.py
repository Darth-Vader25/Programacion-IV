"""Aplicación web de la biblioteca personal (Flask + KeyDB).

Este archivo solo define rutas y coordina las plantillas con la lógica:
    - models.py  -> esquema y validaciones
    - crud.py    -> operaciones sobre KeyDB
    - config.py  -> configuración
    - templates/ -> vistas HTML (Jinja2)
"""
from flask import Flask, flash, redirect, render_template, request, url_for

import crud
import models
from config import Config
from crud import ErrorBaseDatos
from models import DocumentoInvalido, ESTADOS_LECTURA

app = Flask(__name__)
app.config.from_object(Config)

CAMPOS_FORMULARIO = ("titulo", "autor", "genero", "estado_lectura")
CRITERIOS = {"titulo": "Título", "autor": "Autor", "genero": "Género"}
CLASES_ESTADO = {
    "Pendiente": "bg-secondary",
    "Leyendo": "bg-primary",
    "Leído": "bg-success",
}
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
    criterio = request.args.get("criterio", "titulo").strip() or "titulo"
    texto = request.args.get("texto", "").strip()
    buscando = bool(texto)

    libros, invalidos = [], []
    try:
        if buscando:
            libros, invalidos = crud.buscar_libros(criterio, texto)
        else:
            libros, invalidos = crud.listar_libros()
    except ERRORES_APP as e:
        flash(str(e), "danger")

    return render_template(
        "listado.html",
        libros=libros,
        invalidos=invalidos,
        criterio=criterio,
        texto=texto,
        buscando=buscando,
        criterios=CRITERIOS,
        clases_estado=CLASES_ESTADO,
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


@app.route("/libros/<int:libro_id>/eliminar", methods=["POST"])
def eliminar(libro_id):
    try:
        if crud.eliminar_libro(str(libro_id)):
            flash("Libro eliminado.", "success")
        else:
            flash("No existe un libro con ese ID.", "warning")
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
