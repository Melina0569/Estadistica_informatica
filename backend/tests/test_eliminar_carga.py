import unittest

from flask import Flask
from sqlalchemy import text

from extensions import db
from models.estudiantes import Estudiante, Ingreso, Matricula
from models.historial_cargas import HistorialCarga, HistorialCargaCambio
from routes.dashboard import (
    _snapshot_modelo,
    dashboard_bp,
    eliminar_carga,
)
from routes.estudiantes import _snapshot_modelo as _snapshot_carga


class EliminarCargaTests(unittest.TestCase):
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
        db.session.execute(text("PRAGMA foreign_keys = ON"))

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def test_keeps_ingreso_when_a_retained_matricula_references_it(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        ingreso = Ingreso(modalidad_ingreso="Regular")
        db.session.add_all([carga, ingreso])
        db.session.flush()

        matricula = Matricula(
            periodo_mat="20231",
            regimen_matricula="S",
            permanencia="1",
            primer_mat="20231",
            ciclo=1,
            creditos_acum_sem=0,
            promedio_pond=12.345,
            id_ingreso=ingreso.id_ingreso,
        )
        db.session.add(matricula)
        db.session.flush()
        carga_id = carga.id_carga
        ingreso_id = ingreso.id_ingreso
        matricula_id = matricula.id_matricula

        db.session.add_all([
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="creado",
                valores_nuevos=_snapshot_modelo(ingreso),
            ),
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Matricula.__tablename__,
                clave_registro=str(matricula_id),
                operacion="creado",
                valores_nuevos=_snapshot_carga(matricula),
            ),
        ])
        db.session.commit()
        matricula.ciclo = 2
        db.session.commit()
        db.session.expire_all()

        response, status = eliminar_carga(carga.id_carga)
        result = response.get_json()

        self.assertEqual(status, 200)
        self.assertTrue(result["advertencias"])
        self.assertIsNotNone(db.session.get(Ingreso, ingreso.id_ingreso))
        self.assertIsNotNone(db.session.get(Matricula, matricula.id_matricula))
        self.assertEqual(
            db.session.get(HistorialCarga, carga.id_carga).estado,
            "Revertida parcialmente",
        )

    def test_preview_and_reversion_report_student_kept_for_related_ingreso(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        estudiante = Estudiante(
            id_codigo_alumno="A1234567",
            tipo_doc_id="DNI",
            nombres="Estudiante",
            sexo="F",
            distrito_domicilio="Lima",
        )
        db.session.add_all([carga, estudiante])
        db.session.flush()

        ingreso = Ingreso(
            modalidad_ingreso="Regular",
            id_codigo_alumno=estudiante.id_codigo_alumno,
        )
        db.session.add(ingreso)
        db.session.flush()
        carga_id = carga.id_carga
        estudiante_id = estudiante.id_codigo_alumno
        db.session.add(HistorialCargaCambio(
            id_carga=carga_id,
            tabla=Estudiante.__tablename__,
            clave_registro=estudiante_id,
            operacion="creado",
            valores_nuevos=_snapshot_modelo(estudiante),
        ))
        db.session.commit()

        preview_response = self.app.test_client().get(
            f"/api/cargas/{carga_id}/previsualizacion"
        )
        preview = preview_response.get_json()

        self.assertEqual(preview_response.status_code, 200)
        self.assertEqual(preview["resumen"]["totalEliminar"], 0)
        self.assertEqual(preview["resumen"]["totalConservar"], 1)
        self.assertEqual(preview["resumen"]["conservar"]["estudiante"], 1)
        self.assertIsNotNone(db.session.get(Estudiante, estudiante_id))
        self.assertEqual(
            db.session.get(HistorialCarga, carga_id).estado,
            "Completado",
        )

        response, status = eliminar_carga(carga_id)
        result = response.get_json()

        self.assertEqual(status, 200)
        self.assertEqual(result["estado"], "Revertida parcialmente")
        self.assertEqual(result["resumen"]["totalConservar"], 1)
        self.assertIsNotNone(db.session.get(Estudiante, estudiante_id))

    def test_deletes_ingreso_when_its_matricula_is_also_reverted(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        ingreso = Ingreso(modalidad_ingreso="Regular")
        db.session.add_all([carga, ingreso])
        db.session.flush()

        matricula = Matricula(
            periodo_mat="20231",
            regimen_matricula="S",
            permanencia="1",
            primer_mat="20231",
            creditos_acum_sem=0,
            promedio_pond=0,
            id_ingreso=ingreso.id_ingreso,
        )
        db.session.add(matricula)
        db.session.flush()
        carga_id = carga.id_carga
        ingreso_id = ingreso.id_ingreso
        matricula_id = matricula.id_matricula

        db.session.add_all([
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="creado",
                valores_nuevos=_snapshot_modelo(ingreso),
            ),
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Matricula.__tablename__,
                clave_registro=str(matricula_id),
                operacion="creado",
                valores_nuevos=_snapshot_carga(matricula),
            ),
        ])
        db.session.commit()
        db.session.expire_all()

        _, status = eliminar_carga(carga_id)

        self.assertEqual(status, 200)
        self.assertIsNone(db.session.get(Ingreso, ingreso_id))
        self.assertIsNone(db.session.get(Matricula, matricula_id))

    def test_deletes_ingreso_created_and_modified_by_same_load(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        ingreso = Ingreso(
            modalidad_ingreso="Regular",
            tipo_preparacion=None,
        )
        db.session.add_all([carga, ingreso])
        db.session.flush()

        snapshot_creacion = _snapshot_modelo(ingreso)
        ingreso.tipo_preparacion = "OTRO"
        snapshot_modificacion = _snapshot_modelo(ingreso)
        carga_id = carga.id_carga
        ingreso_id = ingreso.id_ingreso

        db.session.add_all([
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="creado",
                valores_nuevos=snapshot_creacion,
            ),
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="modificado",
                valores_anteriores=snapshot_creacion,
                valores_nuevos=snapshot_modificacion,
            ),
        ])
        db.session.commit()

        db.session.expire_all()
        carga = db.session.get(HistorialCarga, carga_id)
        carga.cambios.reverse()

        _, status = eliminar_carga(carga_id)

        self.assertEqual(status, 200)
        self.assertIsNone(db.session.get(Ingreso, ingreso_id))

    def test_restores_all_modifications_to_an_existing_ingreso(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        ingreso = Ingreso(
            modalidad_ingreso="Regular",
            tipo_preparacion=None,
        )
        db.session.add_all([carga, ingreso])
        db.session.flush()

        snapshot_original = _snapshot_modelo(ingreso)
        ingreso.tipo_preparacion = "OTRO"
        snapshot_primera_modificacion = _snapshot_modelo(ingreso)
        ingreso.tipo_preparacion = "OTRO2"
        snapshot_ultima_modificacion = _snapshot_modelo(ingreso)
        carga_id = carga.id_carga
        ingreso_id = ingreso.id_ingreso

        db.session.add_all([
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="modificado",
                valores_anteriores=snapshot_original,
                valores_nuevos=snapshot_primera_modificacion,
            ),
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="modificado",
                valores_anteriores=snapshot_primera_modificacion,
                valores_nuevos=snapshot_ultima_modificacion,
            ),
        ])
        db.session.commit()

        _, status = eliminar_carga(carga_id)

        self.assertEqual(status, 200)
        self.assertEqual(
            db.session.get(Ingreso, ingreso_id).tipo_preparacion,
            None,
        )

    def test_preserves_created_ingreso_when_another_active_load_uses_it(self):
        carga = HistorialCarga(
            nombre_archivo="carga.xlsx",
            estado="Completado",
        )
        carga_activa = HistorialCarga(
            nombre_archivo="carga-posterior.xlsx",
            estado="Completado",
        )
        ingreso = Ingreso(
            modalidad_ingreso="Regular",
            tipo_preparacion=None,
        )
        db.session.add_all([carga, carga_activa, ingreso])
        db.session.flush()

        snapshot_creacion = _snapshot_modelo(ingreso)
        ingreso.tipo_preparacion = "OTRO"
        snapshot_modificacion = _snapshot_modelo(ingreso)
        carga_id = carga.id_carga
        ingreso_id = ingreso.id_ingreso

        db.session.add_all([
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="creado",
                valores_nuevos=snapshot_creacion,
            ),
            HistorialCargaCambio(
                id_carga=carga_id,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="modificado",
                valores_anteriores=snapshot_creacion,
                valores_nuevos=snapshot_modificacion,
            ),
            HistorialCargaCambio(
                id_carga=carga_activa.id_carga,
                tabla=Ingreso.__tablename__,
                clave_registro=str(ingreso_id),
                operacion="modificado",
                valores_anteriores=snapshot_modificacion,
                valores_nuevos=snapshot_modificacion,
            ),
        ])
        db.session.commit()

        _, status = eliminar_carga(carga_id)

        self.assertEqual(status, 200)
        self.assertEqual(
            db.session.get(Ingreso, ingreso_id).tipo_preparacion,
            "OTRO",
        )


if __name__ == "__main__":
    unittest.main()
