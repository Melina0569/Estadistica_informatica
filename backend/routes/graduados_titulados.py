
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from datetime import date
from decimal import Decimal

from backend.extensions import db

from backend.models.graduados_titulados import (
    Facultad,
    Programa,
    Especialidad,
    GradoTitulo,
    ModalidadObtencion,
    Persona,
    Registro
)


graduados_bp = Blueprint(
    "graduados_titulados",
    __name__,
    url_prefix="/api/graduados-titulados"
)


# ==========================================================
# FUNCIONES AUXILIARES
# ==========================================================

def convertir_fecha(valor):
    if not valor:
        return None
    return date.fromisoformat(valor)


def convertir_decimal(valor):
    if valor is None or valor == "":
        return None
    return Decimal(str(valor))


def serializar_registro(registro):
    persona = registro.persona

    return {
        "id_registro": registro.id_registro,
        "persona": {
            "id_persona": persona.id_persona,
            "tipo_doc": persona.tipo_doc,
            "apellido_pat": persona.apellido_pat,
            "apellido_mat": persona.apellido_mat,
            "nombres": persona.nombres,
            "sexo": persona.sexo
        },
        "id_persona": registro.id_persona,
        "id_programa": registro.id_programa,
        "id_especialidad": registro.id_especialidad,
        "id_grado_titulo": registro.id_grado_titulo,
        "id_modalidad_obtencion": registro.id_modalidad_obtencion,
        "cod_alumno": registro.cod_alumno,
        "primera_matricula": (
            registro.primera_matricula.isoformat()
            if registro.primera_matricula else None
        ),
        "modalidad_sustentacion": registro.modalidad_sustentacion,
        "modalidad_estudio": registro.modalidad_estudio,
        "promedio_ponderado": (
            float(registro.promedio_ponderado)
            if registro.promedio_ponderado is not None else None
        ),
        "resolucion": registro.resolucion,
        "anio_ingreso": registro.anio_ingreso,
        "egreso": registro.egreso.isoformat() if registro.egreso else None,
        "emision_diploma": (
            registro.emision_diploma.isoformat()
            if registro.emision_diploma else None
        )
    }


def obtener_datos_registro(data):
    campos_fecha = [
        "primera_matricula",
        "egreso",
        "emision_diploma"
    ]

    campos_decimal = ["promedio_ponderado"]

    datos = {}

    campos_permitidos = [
        "id_persona",
        "id_programa",
        "id_especialidad",
        "id_grado_titulo",
        "id_modalidad_obtencion",
        "cod_alumno",
        "primera_matricula",
        "modalidad_sustentacion",
        "modalidad_estudio",
        "promedio_ponderado",
        "resolucion",
        "anio_ingreso",
        "egreso",
        "emision_diploma"
    ]

    for campo in campos_permitidos:
        if campo not in data:
            continue

        valor = data[campo]

        if campo in campos_fecha:
            valor = convertir_fecha(valor)

        elif campo in campos_decimal:
            valor = convertir_decimal(valor)

        elif campo in (
            "id_programa",
            "id_especialidad",
            "id_grado_titulo",
            "id_modalidad_obtencion",
            "anio_ingreso"
        ):
            valor = int(valor) if valor not in (None, "") else None

        datos[campo] = valor

    return datos


# ==========================================================
# 1. CONSULTAR REGISTROS
# ==========================================================

@graduados_bp.route("/", methods=["GET"])
def listar_registros():

    try:
        consulta = Registro.query

        codigo = request.args.get("cod_alumno")
        documento = request.args.get("id_persona")
        programa = request.args.get("id_programa")
        grado = request.args.get("id_grado_titulo")

        if codigo:
            consulta = consulta.filter(
                Registro.cod_alumno == codigo
            )

        if documento:
            consulta = consulta.filter(
                Registro.id_persona == documento
            )

        if programa:
            consulta = consulta.filter(
                Registro.id_programa == int(programa)
            )

        if grado:
            consulta = consulta.filter(
                Registro.id_grado_titulo == int(grado)
            )

        registros = consulta.order_by(
            Registro.id_registro.desc()
        ).all()

        return jsonify({
            "success": True,
            "total": len(registros),
            "data": [
                serializar_registro(r)
                for r in registros
            ]
        }), 200

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Los parámetros de búsqueda no son válidos."
        }), 400

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Error al consultar los registros."
        }), 500


# ==========================================================
# 2. CONSULTAR UN REGISTRO
# ==========================================================

@graduados_bp.route("/<int:id_registro>", methods=["GET"])
def obtener_registro(id_registro):

    registro = db.session.get(Registro, id_registro)

    if not registro:
        return jsonify({
            "success": False,
            "message": "Registro no encontrado."
        }), 404

    return jsonify({
        "success": True,
        "data": serializar_registro(registro)
    }), 200


# ==========================================================
# 3. REGISTRAR PERSONA Y REGISTRO
# ==========================================================

@graduados_bp.route("/", methods=["POST"])
def crear_registro():

    data = request.get_json(silent=True) or {}

    persona_data = data.get("persona")

    if not isinstance(persona_data, dict):
        return jsonify({
            "success": False,
            "message": "Debe proporcionar los datos de la persona."
        }), 400

    campos_obligatorios = [
        "id_persona",
        "tipo_doc",
        "apellido_pat",
        "nombres",
        "sexo"
    ]

    faltantes = [
        campo for campo in campos_obligatorios
        if not persona_data.get(campo)
    ]

    if faltantes:
        return jsonify({
            "success": False,
            "message": "Faltan datos obligatorios de la persona.",
            "campos": faltantes
        }), 400

    try:
        id_persona = str(persona_data["id_persona"])

        persona = db.session.get(Persona, id_persona)

        if persona:
            # Se reutiliza la persona existente.
            # No se sobrescriben sus datos personales.
            pass
        else:
            persona = Persona(
                id_persona=id_persona,
                tipo_doc=persona_data["tipo_doc"],
                apellido_pat=persona_data["apellido_pat"],
                apellido_mat=persona_data.get("apellido_mat"),
                nombres=persona_data["nombres"],
                sexo=persona_data["sexo"]
            )
            db.session.add(persona)
            db.session.flush()

        datos = obtener_datos_registro(data)

        if datos.get("id_persona") not in (None, id_persona):
            db.session.rollback()
            return jsonify({
                "success": False,
                "message": "El documento del registro no coincide con la persona."
            }), 400

        datos["id_persona"] = id_persona

        registro = Registro(**datos)

        db.session.add(registro)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Registro creado correctamente.",
            "data": serializar_registro(registro)
        }), 201

    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Verifique los formatos de los datos enviados."
        }), 400

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": (
                "No se pudo registrar. Verifique las claves foráneas, "
                "las restricciones y los posibles registros duplicados."
            )
        }), 409

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Error interno al crear el registro."
        }), 500


# ==========================================================
# 4. ACTUALIZAR REGISTRO
# ==========================================================

@graduados_bp.route("/<int:id_registro>", methods=["PUT"])
def actualizar_registro(id_registro):

    registro = db.session.get(Registro, id_registro)

    if not registro:
        return jsonify({
            "success": False,
            "message": "Registro no encontrado."
        }), 404

    data = request.get_json(silent=True) or {}

    try:
        if "persona" in data:
            persona_data = data["persona"]

            if not isinstance(persona_data, dict):
                return jsonify({
                    "success": False,
                    "message": "Los datos de persona deben ser un objeto."
                }), 400

            persona = registro.persona

            campos_persona = [
                "tipo_doc",
                "apellido_pat",
                "apellido_mat",
                "nombres",
                "sexo"
            ]

            for campo in campos_persona:
                if campo in persona_data:
                    setattr(persona, campo, persona_data[campo])

        datos = obtener_datos_registro(data)

        if (
            "id_persona" in datos
            and datos["id_persona"] != registro.id_persona
        ):
            return jsonify({
                "success": False,
                "message": "No se permite cambiar la persona del registro."
            }), 400

        datos.pop("id_persona", None)

        for campo, valor in datos.items():
            setattr(registro, campo, valor)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Registro actualizado correctamente.",
            "data": serializar_registro(registro)
        }), 200

    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Verifique los formatos de los datos."
        }), 400

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "No se pudo actualizar. Verifique las restricciones."
        }), 409

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Error al actualizar el registro."
        }), 500


# ==========================================================
# 5. ELIMINAR REGISTRO
# ==========================================================

@graduados_bp.route("/<int:id_registro>", methods=["DELETE"])
def eliminar_registro(id_registro):

    registro = db.session.get(Registro, id_registro)

    if not registro:
        return jsonify({
            "success": False,
            "message": "Registro no encontrado."
        }), 404

    try:
        db.session.delete(registro)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Registro eliminado correctamente."
        }), 200

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "No se pudo eliminar el registro."
        }), 409

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Error al eliminar el registro."
        }), 500


# ==========================================================
# 6. CATÁLOGOS
# ==========================================================

@graduados_bp.route("/catalogos", methods=["GET"])
def obtener_catalogos():

    try:
        facultades = Facultad.query.order_by(
            Facultad.nomb_facultad
        ).all()

        programas = Programa.query.order_by(
            Programa.nombre_programa
        ).all()

        especialidades = Especialidad.query.order_by(
            Especialidad.especialidad_nombre
        ).all()

        grados = GradoTitulo.query.order_by(
            GradoTitulo.grado
        ).all()

        modalidades = ModalidadObtencion.query.order_by(
            ModalidadObtencion.nombre_modalidad
        ).all()

        return jsonify({
            "success": True,
            "data": {
                "facultades": [
                    {
                        "id": f.id_facultad,
                        "nombre": f.nomb_facultad
                    } for f in facultades
                ],
                "programas": [
                    {
                        "id": p.id_programa,
                        "id_facultad": p.id_facultad,
                        "nombre": p.nombre_programa
                    } for p in programas
                ],
                "especialidades": [
                    {
                        "id": e.id_especialidad,
                        "id_programa": e.id_programa,
                        "nombre": e.especialidad_nombre
                    } for e in especialidades
                ],
                "grados_titulos": [
                    {
                        "id": g.id_grado_titulo,
                        "nombre": g.grado
                    } for g in grados
                ],
                "modalidades_obtencion": [
                    {
                        "id": m.id_modalidad_obtencion,
                        "nombre": m.nombre_modalidad
                    } for m in modalidades
                ]
            }
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Error al consultar los catálogos."
        }), 500


# ==========================================================
# 7. CONSULTAR PERSONA POR DOCUMENTO
# ==========================================================

@graduados_bp.route("/personas/<string:id_persona>", methods=["GET"])
def obtener_persona(id_persona):

    persona = db.session.get(Persona, id_persona)

    if not persona:
        return jsonify({
            "success": False,
            "message": "Persona no encontrada."
        }), 404

    return jsonify({
        "success": True,
        "data": {
            "id_persona": persona.id_persona,
            "tipo_doc": persona.tipo_doc,
            "apellido_pat": persona.apellido_pat,
            "apellido_mat": persona.apellido_mat,
            "nombres": persona.nombres,
            "sexo": persona.sexo
        }
    }), 200
