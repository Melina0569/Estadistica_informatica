import unittest

from flask import Flask

from extensions import db
from models.estudiantes import Estudiante, Facultad, Ingreso, Matricula, Programa
from routes.analisis import analisis_bp


class AnalisisTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
        )
        self.app.register_blueprint(analisis_bp)
        db.init_app(self.app)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def _crear_estudiante(self, codigo, facultad):
        estudiante = Estudiante(
            id_codigo_alumno=codigo,
            tipo_doc_id="DNI",
            nombres="Estudiante",
            sexo="F",
            distrito_domicilio="Lima",
        )
        programa = Programa(
            cod_prog=codigo[-3:],
            nombre_prog=f"Programa {facultad}",
            facultad=Facultad(
                id_facultad=facultad,
                nomb_facultad=f"Facultad {facultad}",
            ),
        )
        db.session.add_all([estudiante, programa])
        db.session.flush()
        ingreso_antiguo = Ingreso(
            modalidad_ingreso="Regular",
            periodo_ingreso="20231",
            id_codigo_alumno=codigo,
        )
        ingreso_actual = Ingreso(
            modalidad_ingreso="Regular",
            periodo_ingreso="20242",
            id_codigo_alumno=codigo,
            programa=programa,
        )
        db.session.add_all([ingreso_antiguo, ingreso_actual])
        db.session.flush()
        db.session.add_all([
            Matricula(
                id_ingreso=ingreso_actual.id_ingreso,
                periodo_mat="20241",
                regimen_matricula="R",
                permanencia="A",
                primer_mat="2023-1",
                creditos_acum_sem=20,
                creditos_acum_total=60,
                promedio_pond=15.5,
            ),
            Matricula(
                id_ingreso=ingreso_actual.id_ingreso,
                periodo_mat="20242",
                regimen_matricula="R",
                permanencia="A",
                primer_mat="2023-1",
                creditos_acum_sem=20,
                creditos_acum_total=70,
                promedio_pond=16.5,
            ),
        ])

    def test_analysis_uses_latest_entry_and_one_row_per_student(self):
        self._crear_estudiante("00000001", "01")
        db.session.commit()

        respuesta = self.client.post("/api/analisis/tabla", json={
            "fila": "facultad",
            "metrica": "frecuencia",
        })

        self.assertEqual(respuesta.status_code, 200)
        resultado = respuesta.get_json()
        self.assertEqual(resultado["total_registros"], 1)
        self.assertEqual(resultado["filas"], [
            ["Facultad 01", 1],
            ["Total general", 1],
        ])

    def test_numeric_statistics_use_latest_enrollment_and_save_snapshot(self):
        self._crear_estudiante("00000002", "02")
        db.session.commit()
        configuracion = {
            "fila": "facultad",
            "metrica": "promedio",
            "variable": "promedio_pond",
        }

        respuesta = self.client.post("/api/analisis/reportes", json={
            "nombre": "Promedios por facultad",
            "tipo": "tabla",
            "configuracion": configuracion,
        })

        self.assertEqual(respuesta.status_code, 201)
        reporte = respuesta.get_json()
        self.assertEqual(reporte["resultado"]["filas"], [["Facultad 02", 16.5]])
        consultado = self.client.get(f"/api/analisis/reportes/{reporte['id']}")
        self.assertEqual(consultado.status_code, 200)
        self.assertEqual(consultado.get_json()["resultado"], reporte["resultado"])

    def test_cross_tab_includes_per_row_totals_without_multiplying_matriculas(self):
        self._crear_estudiante("00000004", "04")
        db.session.commit()

        respuesta = self.client.post("/api/analisis/tabla", json={
            "fila": "facultad",
            "columna": "genero",
            "metrica": "frecuencia",
        })

        resultado = respuesta.get_json()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(resultado["columnas"], ["Facultad", "F", "Total"])
        self.assertEqual(resultado["filas"], [
            ["Facultad 04", 1, 1],
            ["Total general", 1, 1],
        ])

    def test_academic_period_filter_uses_latest_matricula_and_displays_label(self):
        self._crear_estudiante("00000005", "05")
        db.session.commit()

        respuesta = self.client.post("/api/analisis/tabla", json={
            "fila": "periodo",
            "metrica": "frecuencia",
            "filtros": {"periodo": "20242"},
        })
        opciones = self.client.get("/api/analisis/opciones").get_json()

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json()["filas"], [
            ["2024-2", 1],
            ["Total general", 1],
        ])
        self.assertIn(
            {"valor": "20242", "texto": "2024-2"},
            opciones["filtros"]["periodo"],
        )

    def test_invalid_dimension_is_rejected(self):
        respuesta = self.client.post("/api/analisis/tabla", json={
            "fila": "nombre_de_tabla",
            "metrica": "frecuencia",
        })
        self.assertEqual(respuesta.status_code, 400)

    def test_options_are_from_the_student_dataset_and_report_can_be_exported(self):
        self._crear_estudiante("00000003", "03")
        db.session.commit()

        opciones = self.client.get("/api/analisis/opciones")
        self.assertEqual(opciones.status_code, 200)
        self.assertEqual(
            opciones.get_json()["filtros"]["facultad"],
            [{"valor": "Facultad 03", "texto": "Facultad 03"}],
        )
        creado = self.client.post("/api/analisis/reportes", json={
            "nombre": "Frecuencias",
            "tipo": "tabla",
            "configuracion": {"fila": "facultad", "metrica": "frecuencia"},
        })
        id_reporte = creado.get_json()["id"]

        exportacion = self.client.get(
            f"/api/analisis/reportes/{id_reporte}/exportar?formato=xlsx"
        )
        self.assertEqual(exportacion.status_code, 200)
        self.assertIn(
            "spreadsheetml",
            exportacion.headers["Content-Type"],
        )
        renombrado = self.client.patch(
            f"/api/analisis/reportes/{id_reporte}",
            json={"nombre": "Frecuencias por facultad"},
        )
        self.assertEqual(renombrado.get_json()["nombre"], "Frecuencias por facultad")
        eliminado = self.client.delete(f"/api/analisis/reportes/{id_reporte}")
        self.assertEqual(eliminado.status_code, 200)
        self.assertEqual(
            self.client.get(f"/api/analisis/reportes/{id_reporte}").status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
