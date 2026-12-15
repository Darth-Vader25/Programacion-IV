"""Pruebas de las validaciones y del repositorio.

Ejecutar desde la carpeta del proyecto:
    python -m unittest -v
"""
import os
import tempfile
import unittest

from modelo import (
    Articulo,
    ErrorValidacion,
    validar_cantidad,
    validar_descripcion,
    validar_id,
    validar_nombre,
    validar_precio,
)
from repositorio import RepositorioArticulos


class TestValidaciones(unittest.TestCase):
    def test_cantidad_acepta_punto_y_coma(self):
        self.assertEqual(validar_cantidad("2,5"), 2.5)
        self.assertEqual(validar_cantidad("3.25"), 3.25)

    def test_cantidad_rechaza_valores_invalidos(self):
        for valor in ["", "abc", "0", "-1", "nan", "inf"]:
            with self.subTest(valor=valor), self.assertRaises(ErrorValidacion):
                validar_cantidad(valor)

    def test_precio_cero_es_valido_y_negativo_no(self):
        self.assertEqual(validar_precio("0"), 0.0)
        with self.assertRaises(ErrorValidacion):
            validar_precio("-3")

    def test_nombre_vacio_o_demasiado_largo(self):
        with self.assertRaises(ErrorValidacion):
            validar_nombre("   ")
        with self.assertRaises(ErrorValidacion):
            validar_nombre("x" * 101)
        self.assertEqual(validar_nombre("  Lápices  "), "Lápices")

    def test_descripcion_puede_estar_vacia(self):
        self.assertEqual(validar_descripcion(""), "")

    def test_id_debe_ser_entero_positivo(self):
        self.assertEqual(validar_id("3"), 3)
        for valor in ["0", "-2", "abc", "", "1.5"]:
            with self.subTest(valor=valor), self.assertRaises(ErrorValidacion):
                validar_id(valor)

    def test_total_es_cantidad_por_precio(self):
        self.assertEqual(Articulo("Caja", "Materiales", 3, 2.5).total, 7.5)


class TestRepositorio(unittest.TestCase):
    def setUp(self):
        self._carpeta = tempfile.TemporaryDirectory()
        ruta = os.path.join(self._carpeta.name, "prueba.db")
        self.repo = RepositorioArticulos(ruta)

    def tearDown(self):
        self.repo.cerrar()  # primero cerrar, para poder borrar el archivo en Windows
        self._carpeta.cleanup()

    def _insertar(self, nombre, categoria="Materiales", cantidad=1, precio=1.0, descripcion=""):
        return self.repo.insertar(Articulo(nombre, categoria, cantidad, precio, descripcion))

    def test_insertar_y_obtener(self):
        nuevo_id = self._insertar("Lápices", "Materiales", 10, 0.5, "Caja de 12")
        articulo = self.repo.obtener(nuevo_id)
        self.assertEqual(articulo.nombre, "Lápices")
        self.assertEqual(articulo.cantidad, 10.0)
        self.assertEqual(articulo.descripcion, "Caja de 12")
        self.assertEqual(articulo.total, 5.0)

    def test_obtener_inexistente_devuelve_none(self):
        self.assertIsNone(self.repo.obtener(999))

    def test_listar_en_orden_de_registro(self):
        self._insertar("B")
        self._insertar("A")
        self.assertEqual([a.nombre for a in self.repo.listar()], ["B", "A"])

    def test_buscar_por_nombre_y_categoria_sin_distinguir_mayusculas(self):
        self._insertar("Caja de cartón", "Materiales")
        self._insertar("Café", "Alimentos")
        self.assertEqual([a.nombre for a in self.repo.buscar("nombre", "CAJA")], ["Caja de cartón"])
        self.assertEqual([a.nombre for a in self.repo.buscar("categoria", "alim")], ["Café"])

    def test_el_simbolo_porcentaje_se_busca_como_texto(self):
        self._insertar("Pintura 100%")
        self._insertar("Pintura")
        resultados = self.repo.buscar("nombre", "%")
        self.assertEqual([a.nombre for a in resultados], ["Pintura 100%"])

    def test_campo_de_busqueda_no_valido(self):
        with self.assertRaises(ValueError):
            self.repo.buscar("precio", "x")

    def test_actualizar_cambia_los_campos(self):
        nuevo_id = self._insertar("Papel", cantidad=2, precio=1.0)
        articulo = self.repo.obtener(nuevo_id)
        articulo.cantidad = 5
        articulo.precio_unitario = 2.0
        self.assertTrue(self.repo.actualizar(articulo))
        self.assertEqual(self.repo.obtener(nuevo_id).total, 10.0)

    def test_actualizar_sin_id_lanza_error(self):
        with self.assertRaises(ValueError):
            self.repo.actualizar(Articulo("X", "Y", 1, 1))

    def test_eliminar(self):
        nuevo_id = self._insertar("Temporal")
        self.assertTrue(self.repo.eliminar(nuevo_id))
        self.assertFalse(self.repo.eliminar(nuevo_id))
        self.assertIsNone(self.repo.obtener(nuevo_id))


if __name__ == "__main__":
    unittest.main()
