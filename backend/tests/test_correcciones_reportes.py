import unittest
from unittest.mock import patch

from flask import Flask
import pandas as pd

from extensions import db
from models.correcciones import CorreccionReporte, ReporteValidacion
from models.historial_cargas import HistorialCarga
from routes.correcciones import correcciones_bp
from routes.estudiantes import _guardar_reporte_validacion


class ReporteCorreccionesTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
        )
        db.init_app(self.app)
        self.app.register_blueprint(correcciones_bp)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def crear_reporte(self):
        carga = HistorialCarga(
            nombre_archivo="estudiantes.xlsx",
            estado="En corrección",
            inconsistencias=3,
        )
        db.session.add(carga)
        db.session.flush()
        reporte = ReporteValidacion(
            id_carga=carga.id_carga,
            nombre_archivo=carga.nombre_archivo,
            total_filas=3,
            total_inconsistencias=3,
            resumen_inconsistencias=[
                {
                    "campo": "nombres",
                    "tipo": "VACIO",
                    "mensaje": "Nombres obligatorios vacíos",
                    "cantidad": 2,
                },
                {
                    "campo": "modalidad_ingreso",
                    "tipo": "VACIO",
                    "mensaje": "Modalidad de ingreso vacía",
                    "cantidad": 1,
                },
            ],
            detalle_inconsistencias=[
                {
                    "campo": "nombres",
                    "tipo": "VACIO",
                    "mensaje": "Nombres obligatorios vacíos",
                    "fila_excel": 2,
                    "valor_actual": None,
                },
                {
                    "campo": "nombres",
                    "tipo": "VACIO",
                    "mensaje": "Nombres obligatorios vacíos",
                    "fila_excel": 3,
                    "valor_actual": "",
                },
                {
                    "campo": "modalidad_ingreso",
                    "tipo": "VACIO",
                    "mensaje": "Modalidad de ingreso vacía",
                    "fila_excel": 4,
                    "valor_actual": None,
                },
            ],
            estado="en_correccion",
        )
        db.session.add(reporte)
        db.session.commit()
        return carga, reporte

    def test_file_details_are_paged_and_keep_category_metadata(self):
        self.crear_reporte()

        response = self.client.get(
            "/api/correcciones/reporte-activo/detalle"
            "?indice=0&pagina=2&limite=1"
        )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["cantidad"], 2)
        self.assertEqual(result["total_filas"], 2)
        self.assertEqual(result["paginas"], 2)
        self.assertEqual(result["mensaje"], "Nombres obligatorios vacíos")
        self.assertEqual(result["registros"][0]["fila_excel"], 3)
        self.assertEqual(result["registros"][0]["valor_actual"], "")

    def test_inconsistency_summary_returns_totals_and_category_indexes(self):
        self.crear_reporte()

        response = self.client.get("/api/correcciones/inconsistencias")

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["tipos"], 2)
        self.assertEqual(
            [item["indice"] for item in result["inconsistencias"]],
            [0, 1],
        )
        self.assertEqual(
            [item["cantidad"] for item in result["inconsistencias"]],
            [2, 1],
        )

    def test_inconsistent_report_is_an_error_not_a_zero_indicator(self):
        carga, reporte = self.crear_reporte()
        reporte.total_inconsistencias = 0
        reporte.resumen_inconsistencias = []
        db.session.commit()

        response = self.client.get("/api/correcciones/inconsistencias")

        self.assertEqual(response.status_code, 409)
        error = response.get_json()["error"]
        self.assertIn(
            f"historial de la carga {carga.id_carga} "
            "(historial: 3, reporte: 0, categorías: 0)",
            error,
        )
        self.assertIn(
            "La carga no conserva el archivo original",
            error,
        )

    def test_inconsistent_report_is_rebuilt_from_saved_workbook(self):
        carga, reporte = self.crear_reporte()
        carga.inconsistencias = 1
        carga.archivo_contenido = b"workbook"
        reporte.total_inconsistencias = 0
        reporte.resumen_inconsistencias = []
        reporte.detalle_inconsistencias = []
        db.session.commit()
        resultado = {
            "estado": "NO_APTO",
            "total_inconsistencias": 1,
            "resumen_inconsistencias": [{
                "campo": "nombres",
                "tipo": "VACIO",
                "mensaje": "Nombres obligatorios vacíos",
                "cantidad": 1,
                "filas": [2],
            }],
            "inconsistencias": [{
                "campo": "nombres",
                "tipo": "VACIO",
                "mensaje": "Nombres obligatorios vacíos",
                "fila_excel": 2,
                "valor_actual": None,
            }],
        }
        with (
            patch(
                "routes.estudiantes.pd.read_excel",
                return_value=pd.DataFrame({"Nombres": [None]}),
            ),
            patch("routes.estudiantes._dtype_lectura_excel", return_value={}),
            patch("routes.estudiantes._validar_columnas_presentes", return_value=[]),
            patch("routes.estudiantes._aplicar_correcciones_pendientes", side_effect=lambda _, df: df),
            patch("routes.estudiantes._limpiar_dataframe", side_effect=lambda df: df),
            patch(
                "routes.estudiantes.normalizar_colegios_automaticamente",
                side_effect=lambda df: (df, []),
            ),
            patch("routes.estudiantes.analizar_calidad_datos", return_value=resultado),
        ):
            response = self.client.get("/api/correcciones/inconsistencias")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total"], 1)
        db.session.refresh(reporte)
        self.assertEqual(reporte.total_inconsistencias, 1)
        self.assertEqual(
            reporte.detalle_inconsistencias[0]["fila_excel"],
            2,
        )

    def test_large_file_detail_response_is_limited_to_one_page(self):
        carga, reporte = self.crear_reporte()
        reporte.resumen_inconsistencias = [
            {
                "campo": "nombres",
                "tipo": "VACIO",
                "mensaje": "Nombres obligatorios vacíos",
                "cantidad": 250,
            },
            reporte.resumen_inconsistencias[1],
        ]
        reporte.detalle_inconsistencias = [
            {
                "campo": "nombres",
                "tipo": "VACIO",
                "mensaje": "Nombres obligatorios vacíos",
                "fila_excel": fila,
                "valor_actual": None,
            }
            for fila in range(2, 252)
        ]
        carga.inconsistencias = 251
        reporte.total_inconsistencias = 251
        db.session.commit()

        response = self.client.get(
            "/api/correcciones/reporte-activo/detalle"
            "?indice=0&pagina=3&limite=500"
        )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["cantidad"], 250)
        self.assertEqual(result["total_filas"], 250)
        self.assertEqual(result["limite"], 100)
        self.assertEqual(result["pagina"], 3)
        self.assertEqual(result["paginas"], 3)
        self.assertEqual(len(result["registros"]), 50)

    def test_analysis_persistence_keeps_detail_server_side_and_compacts_summary(self):
        id_carga = _guardar_reporte_validacion(
            "estudiantes.xlsx",
            {
                "estado": "NO_APTO",
                "total_filas": 1,
                "total_inconsistencias": 1,
                "resumen_inconsistencias": [{
                    "campo": "nombres",
                    "tipo": "VACIO",
                    "mensaje": "Nombres obligatorios vacíos",
                    "cantidad": 1,
                    "filas": [2],
                }],
                "inconsistencias": [{
                    "campo": "nombres",
                    "tipo": "VACIO",
                    "mensaje": "Nombres obligatorios vacíos",
                    "fila_excel": 2,
                    "valor_actual": None,
                }],
            },
            "huella",
            b"contenido",
        )

        reporte = ReporteValidacion.query.filter_by(id_carga=id_carga).one()

        self.assertNotIn("filas", reporte.resumen_inconsistencias[0])
        self.assertEqual(
            reporte.detalle_inconsistencias[0]["fila_excel"],
            2,
        )
        self.assertIsNone(
            reporte.detalle_inconsistencias[0]["valor_actual"]
        )

    def test_mass_file_correction_uses_persisted_details_and_keeps_other_category(self):
        carga, reporte = self.crear_reporte()

        response = self.client.put(
            "/api/correcciones/reporte-validacion/correccion",
            json={
                "campo": "nombres",
                "valor": "Nombre corregido",
                "motivo": "Dato confirmado",
            },
        )

        self.assertEqual(response.status_code, 200)
        correccion = CorreccionReporte.query.filter_by(
            id_carga=carga.id_carga,
            campo="nombres",
        ).one()
        self.assertEqual(correccion.filas, [2, 3])
        self.assertEqual(reporte.total_inconsistencias, 1)
        self.assertEqual(
            [item["campo"] for item in reporte.resumen_inconsistencias],
            ["modalidad_ingreso"],
        )
        self.assertEqual(
            [item["campo"] for item in reporte.detalle_inconsistencias],
            ["modalidad_ingreso"],
        )


if __name__ == "__main__":
    unittest.main()
