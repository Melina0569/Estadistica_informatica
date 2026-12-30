import unittest

from flask import Flask

from extensions import db
from models.estudiantes import Estudiante, Ingreso
from routes.dashboard import _cobertura_estudiantes, dashboard_bp


class IndicadoresTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
        )
        self.app.register_blueprint(dashboard_bp)
        db.init_app(self.app)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def test_coverage_counts_students_without_a_usable_entry_year(self):
        estudiantes = [
            Estudiante(
                id_codigo_alumno=codigo,
                tipo_doc_id="DNI",
                nombres="Estudiante",
                sexo="F",
                distrito_domicilio="Lima",
            )
            for codigo in ("A0000001", "A0000002", "A0000003", "A0000004")
        ]
        db.session.add_all(estudiantes)
        db.session.flush()
        db.session.add_all([
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="20231",
                id_codigo_alumno="A0000001",
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="ABCD1",
                id_codigo_alumno="A0000002",
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso=None,
                id_codigo_alumno="A0000003",
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="20232",
                id_codigo_alumno="A0000004",
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="?????",
                id_codigo_alumno="A0000004",
            ),
        ])
        db.session.commit()

        cobertura = _cobertura_estudiantes()

        self.assertEqual(cobertura["estudiantesTotal"], 4)
        self.assertEqual(cobertura["sinPeriodoValido"], 2)

    def test_summary_endpoint_returns_total_and_coverage_separately(self):
        estudiantes = [
            Estudiante(
                id_codigo_alumno=codigo,
                tipo_doc_id="DNI",
                nombres="Estudiante",
                sexo="F",
                distrito_domicilio="Lima",
            )
            for codigo in ("B0000001", "B0000002")
        ]
        db.session.add_all(estudiantes)
        db.session.flush()
        db.session.add_all([
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="20231",
                id_codigo_alumno="B0000001",
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="ABCD1",
                id_codigo_alumno="B0000002",
            ),
        ])
        db.session.commit()

        response = self.app.test_client().get("/api/indicadores/resumen")
        resultado = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(resultado["modulos"]["estudiantes"], 2)
        self.assertEqual(resultado["kpis"]["estudiantes"], 1)
        self.assertEqual(resultado["cobertura"]["estudiantesTotal"], 2)
        self.assertEqual(resultado["cobertura"]["sinPeriodoValido"], 1)

    def test_summary_exposes_unique_historical_ingress_counts_by_year(self):
        estudiante = Estudiante(
            id_codigo_alumno="C0000001",
            tipo_doc_id="DNI",
            nombres="Estudiante",
            sexo="F",
            distrito_domicilio="Lima",
        )
        db.session.add(estudiante)
        db.session.flush()
        db.session.add_all([
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="20231",
                id_codigo_alumno=estudiante.id_codigo_alumno,
            ),
            Ingreso(
                modalidad_ingreso="Regular",
                periodo_ingreso="20232",
                id_codigo_alumno=estudiante.id_codigo_alumno,
            ),
        ])
        db.session.commit()

        respuesta = self.app.test_client().get("/api/indicadores/resumen")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.get_json()["evolucion_ingresantes"],
            [{"anio": "2023", "total": 1}],
        )


if __name__ == "__main__":
    unittest.main()
