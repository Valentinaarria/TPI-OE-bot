import os
import sqlite3
import tempfile
import unittest

import datos.database as db
import procesamiento.estados as est


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_db_name = db.DB_NAME
        self.temp_dir = tempfile.TemporaryDirectory()
        db.DB_NAME = os.path.join(self.temp_dir.name, "test_gestion_bajas.db")
        db.iniciar_base_datos(mostrar_logs=False)

    def tearDown(self) -> None:
        db.DB_NAME = self.original_db_name
        self.temp_dir.cleanup()

    def _obtener_dni_existente(self) -> str:
        with sqlite3.connect(db.DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT dni FROM clientes LIMIT 1")
            fila = cursor.fetchone()
        self.assertIsNotNone(fila)
        return fila[0]

    def test_cambiar_estado_usuario_conserva_dni_si_no_recibe_nuevo(self) -> None:
        chat_id = 101
        dni = self._obtener_dni_existente()

        db.cambiar_estado_usuario(chat_id, est.IDENTIFICACION_CLIENTE, dni)
        sesion_inicial = db.obtener_sesion(chat_id)

        self.assertIsNotNone(sesion_inicial)
        self.assertEqual(sesion_inicial["estado"], est.IDENTIFICACION_CLIENTE)
        self.assertEqual(sesion_inicial["dni"], dni)

        db.cambiar_estado_usuario(chat_id, est.EVALUACION_RETENCION)
        sesion_actualizada = db.obtener_sesion(chat_id)

        self.assertIsNotNone(sesion_actualizada)
        self.assertEqual(sesion_actualizada["estado"], est.EVALUACION_RETENCION)
        self.assertEqual(sesion_actualizada["dni"], dni)
        self.assertEqual(sesion_actualizada["intentos_dni"], 0)

    def test_buscar_oferta_por_antiguedad_devuelve_descuento_esperado(self) -> None:
        oferta_baja = db.buscar_oferta_por_antiguedad(2)
        oferta_alta = db.buscar_oferta_por_antiguedad(12)
        oferta_invalida = db.buscar_oferta_por_antiguedad(-1)

        self.assertIsNotNone(oferta_baja)
        self.assertEqual(oferta_baja["descuento"], 25)

        self.assertIsNotNone(oferta_alta)
        self.assertEqual(oferta_alta["descuento"], 50)

        self.assertIsNone(oferta_invalida)

    def test_obtener_sesion_devuelve_none_si_no_existe(self) -> None:
        self.assertIsNone(db.obtener_sesion(999999))


if __name__ == "__main__":
    unittest.main()

