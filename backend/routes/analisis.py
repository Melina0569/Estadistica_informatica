from io import BytesIO

import pandas as pd
from flask import Blueprint, jsonify, request, send_file
from sqlalchemy import and_, func, select

from extensions import db
from models.analisis import ReporteAnalisis
from models.estudiantes import (
    Beca,
    Especialidad,
    Estudiante,
    Facultad,
    Ingreso,
    Matricula,
    Programa,
)


analisis_bp = Blueprint("analisis", __name__, url_prefix="/api/analisis")
MAX_FILAS_ANALISIS = 500_000

DIMENSIONES = {
    "facultad": ("Facultad", Facultad.nomb_facultad),
    "programa": ("Programa", Programa.nombre_prog),
    "carrera": ("Carrera / especialidad", Especialidad.nomb_especialidad),
    "genero": ("Género", Estudiante.sexo),
    "periodo_ingreso": ("Periodo de ingreso", None),
    "periodo": ("Periodo académico", None),
    "nivel": ("Nivel académico", None),
    "ciclo": ("Ciclo", None),
    "modalidad": ("Modalidad de estudio", None),
    "beca": ("Beca", Beca.nomb_beca),
}
METRICAS = {
    "frecuencia": "Frecuencia",
    "porcentaje": "Porcentaje",
    "suma": "Suma",
    "promedio": "Promedio",
    "mediana": "Mediana",
    "minimo": "Mínimo",
    "maximo": "Máximo",
}
VARIABLES_NUMERICAS = {
    "promedio_pond": ("Promedio ponderado", "numero"),
    "ciclo": ("Ciclo", "numero"),
    "creditos_acum_total": ("Créditos acumulados", "numero"),
    "ranking": ("Ranking", "numero"),
}
FILTROS = {"facultad", "programa", "genero", "periodo", "periodo_ingreso", "nivel"}


def _columnas_datos():
    ingresos = (
        select(
            Ingreso.id_ingreso.label("id_ingreso"),
            Ingreso.id_codigo_alumno.label("id_codigo_alumno"),
            Ingreso.id_prog.label("id_prog"),
            Ingreso.id_especialidad.label("id_especialidad"),
            Ingreso.periodo_ingreso.label("periodo_ingreso"),
            func.row_number().over(
                partition_by=Ingreso.id_codigo_alumno,
                order_by=(
                    Ingreso.periodo_ingreso.desc().nullslast(),
                    Ingreso.id_ingreso.desc(),
                ),
            ).label("fila"),
        )
        .subquery("ingreso_ordenado")
    )
    matriculas = (
        select(
            Matricula.id_ingreso.label("id_ingreso"),
            Matricula.periodo_mat.label("periodo"),
            Matricula.nivel.label("nivel"),
            Matricula.modalidad_estudio.label("modalidad"),
            Matricula.ciclo.label("ciclo"),
            Matricula.promedio_pond.label("promedio_pond"),
            Matricula.creditos_acum_total.label("creditos_acum_total"),
            Matricula.ranking.label("ranking"),
            func.row_number().over(
                partition_by=Matricula.id_ingreso,
                order_by=(
                    Matricula.periodo_mat.desc(),
                    Matricula.id_matricula.desc(),
                ),
            ).label("fila"),
        )
        .subquery("matricula_ordenada")
    )
    return ingresos, matriculas


def _consulta_filas(filtros):
    ingreso, matricula = _columnas_datos()
    columnas = {
        "estudiante": Estudiante.id_codigo_alumno,
        "facultad": Facultad.nomb_facultad,
        "programa": Programa.nombre_prog,
        "carrera": Especialidad.nomb_especialidad,
        "genero": Estudiante.sexo,
        "periodo_ingreso": ingreso.c.periodo_ingreso,
        "periodo": matricula.c.periodo,
        "nivel": matricula.c.nivel,
        "ciclo": matricula.c.ciclo,
        "modalidad": matricula.c.modalidad,
        "beca": Beca.nomb_beca,
        "promedio_pond": matricula.c.promedio_pond,
        "creditos_acum_total": matricula.c.creditos_acum_total,
        "ranking": matricula.c.ranking,
    }
    consulta = (
        select(*(columna.label(nombre) for nombre, columna in columnas.items()))
        .select_from(Estudiante)
        .outerjoin(
            ingreso,
            and_(
                ingreso.c.id_codigo_alumno == Estudiante.id_codigo_alumno,
                ingreso.c.fila == 1,
            ),
        )
        .outerjoin(Programa, Programa.id_prog == ingreso.c.id_prog)
        .outerjoin(Facultad, Facultad.id_facultad == Programa.id_facultad)
        .outerjoin(
            Especialidad,
            Especialidad.id_especialidad == ingreso.c.id_especialidad,
        )
        .outerjoin(Beca, Beca.id_beca == Estudiante.id_beca)
        .outerjoin(
            matricula,
            and_(
                matricula.c.id_ingreso == ingreso.c.id_ingreso,
                matricula.c.fila == 1,
            ),
        )
    )
    for nombre in FILTROS:
        valor = str(filtros.get(nombre) or "").strip()
        if valor:
            consulta = consulta.where(columnas[nombre] == valor)
    total = db.session.execute(
        select(func.count()).select_from(consulta.subquery())
    ).scalar_one()
    if total > MAX_FILAS_ANALISIS:
        raise ValueError(
            "El conjunto supera el límite de 500 000 estudiantes; "
            "aplica filtros más específicos."
        )
    filas = db.session.execute(consulta).mappings().all()
    return pd.DataFrame(filas, columns=columnas.keys())


def _numero(valor):
    if pd.isna(valor):
        return None
    numero = float(valor)
    return int(numero) if numero.is_integer() else round(numero, 4)


def _formatear_periodo(valor):
    texto = str(valor or "").strip()
    if len(texto) == 5 and texto.isdigit():
        return f"{texto[:4]}-{texto[4:]}"
    return texto


def _agregar(df, configuracion):
    fila = configuracion.get("fila")
    columna = configuracion.get("columna") or ""
    metrica = configuracion.get("metrica", "frecuencia")
    variable = configuracion.get("variable", "estudiante")
    if fila not in DIMENSIONES:
        raise ValueError("Selecciona una dimensión de fila válida.")
    if columna and (columna not in DIMENSIONES or columna == fila):
        raise ValueError("Selecciona una dimensión de columna distinta.")
    if metrica not in METRICAS:
        raise ValueError("Selecciona una métrica válida.")
    if metrica not in ("frecuencia", "porcentaje") and variable not in VARIABLES_NUMERICAS:
        raise ValueError("La métrica seleccionada requiere una variable numérica válida.")

    if df.empty:
        medida = "% del total" if metrica == "porcentaje" else METRICAS[metrica]
        return {
            "columnas": [DIMENSIONES[fila][0], medida],
            "filas": [],
            "total_registros": 0,
            "recomendaciones": [],
        }

    datos = df.copy()
    for nombre in DIMENSIONES:
        if nombre in datos:
            datos[nombre] = datos[nombre].fillna("Sin especificar").astype(str).str.strip()
            datos.loc[datos[nombre] == "", nombre] = "Sin especificar"
    for nombre in ("periodo", "periodo_ingreso"):
        datos[nombre] = datos[nombre].map(_formatear_periodo)
    if metrica == "frecuencia":
        valores = (
            pd.crosstab(datos[fila], datos[columna], dropna=False)
            if columna else datos.groupby(fila, dropna=False).size().to_frame("Frecuencia")
        )
    elif metrica == "porcentaje":
        valores = pd.crosstab(datos[fila], datos[columna], dropna=False) if columna else (
            datos.groupby(fila, dropna=False).size().to_frame("Frecuencia")
        )
        if columna:
            denominador = valores.sum(axis=1).replace(0, 1)
            valores = valores.div(denominador, axis=0).mul(100)
        else:
            total = valores["Frecuencia"].sum() or 1
            valores["Frecuencia"] = valores["Frecuencia"].div(total).mul(100)
    else:
        datos[variable] = pd.to_numeric(datos[variable], errors="coerce")
        agregacion = {
            "suma": "sum",
            "promedio": "mean",
            "mediana": "median",
            "minimo": "min",
            "maximo": "max",
        }[metrica]
        if columna:
            valores = datos.pivot_table(
                index=fila,
                columns=columna,
                values=variable,
                aggfunc=agregacion,
                dropna=False,
            )
        else:
            valores = datos.groupby(fila, dropna=False)[variable].agg(agregacion).to_frame(
                METRICAS[metrica]
            )

    valores = valores.sort_index(key=lambda serie: serie.astype(str))
    categorias = [str(valor) for valor in valores.columns]
    encabezados = [DIMENSIONES[fila][0], *categorias]
    matriz = []
    for indice, registro in valores.iterrows():
        celdas = [_numero(valor) for valor in registro.tolist()]
        total_fila = (
            sum(valor for valor in celdas if valor is not None)
            if metrica in ("frecuencia", "porcentaje", "suma")
            else None
        )
        if columna:
            celdas.append(_numero(total_fila))
        matriz.append([str(indice), *celdas])

    if columna and metrica in ("frecuencia", "suma"):
        totales = []
        for posicion in range(valores.shape[1]):
            suma = pd.to_numeric(valores.iloc[:, posicion], errors="coerce").sum()
            totales.append(_numero(suma))
        matriz.append(["Total general", *totales, _numero(sum(v or 0 for v in totales))])
        encabezados.append("Total")
    elif not columna:
        matriz = [[fila_nombre, _numero(valor)] for fila_nombre, valor in zip(
            valores.index, valores.iloc[:, 0]
        )]
        encabezados = [
            DIMENSIONES[fila][0],
            "% del total" if metrica == "porcentaje" else METRICAS[metrica],
        ]
        if metrica in ("frecuencia", "porcentaje", "suma"):
            total_general = pd.to_numeric(valores.iloc[:, 0], errors="coerce").sum()
            matriz.append(["Total general", _numero(total_general)])

    recomendaciones = []
    if not columna and fila != "genero":
        recomendaciones.append({"fila": fila, "columna": "genero", "etiqueta": f"{DIMENSIONES[fila][0]} por género"})
    if not columna and fila != "periodo":
        recomendaciones.append({"fila": fila, "columna": "periodo", "etiqueta": f"{DIMENSIONES[fila][0]} por periodo académico"})
    if fila != "facultad" and (not columna or columna != "facultad"):
        recomendaciones.append({"fila": "facultad", "columna": fila, "etiqueta": f"Comparar {DIMENSIONES[fila][0]} por facultad"})

    return {
        "columnas": encabezados,
        "filas": matriz,
        "total_registros": int(len(datos)),
        "recomendaciones": recomendaciones,
    }


def _calcular(configuracion):
    filtros = configuracion.get("filtros") or {}
    if not isinstance(filtros, dict):
        raise ValueError("Los filtros deben enviarse como un objeto.")
    if set(filtros) - FILTROS:
        raise ValueError("Uno o más filtros no están permitidos.")
    df = _consulta_filas(filtros)
    return _agregar(df, configuracion)


def _serializar_reporte(reporte, incluir_resultado=False):
    dato = {
        "id": reporte.id_reporte,
        "nombre": reporte.nombre,
        "tipo": reporte.tipo,
        "configuracion": reporte.configuracion,
        "creado_en": reporte.creado_en.isoformat(),
        "actualizado_en": reporte.actualizado_en.isoformat(),
    }
    if incluir_resultado:
        dato["resultado"] = reporte.resultado
    return dato


@analisis_bp.get("/opciones")
def opciones_analisis():
    ingreso, matricula = _columnas_datos()
    expresiones = {
        "facultad": Facultad.nomb_facultad,
        "programa": Programa.nombre_prog,
        "carrera": Especialidad.nomb_especialidad,
        "genero": Estudiante.sexo,
        "periodo_ingreso": ingreso.c.periodo_ingreso,
        "periodo": matricula.c.periodo,
        "nivel": matricula.c.nivel,
        "ciclo": matricula.c.ciclo,
        "modalidad": matricula.c.modalidad,
        "beca": Beca.nomb_beca,
    }
    from_stmt = (
        select(*(expresion.label(nombre) for nombre, expresion in expresiones.items()))
        .select_from(Estudiante)
        .outerjoin(ingreso, and_(
            ingreso.c.id_codigo_alumno == Estudiante.id_codigo_alumno,
            ingreso.c.fila == 1,
        ))
        .outerjoin(Programa, Programa.id_prog == ingreso.c.id_prog)
        .outerjoin(Facultad, Facultad.id_facultad == Programa.id_facultad)
        .outerjoin(Especialidad, Especialidad.id_especialidad == ingreso.c.id_especialidad)
        .outerjoin(Beca, Beca.id_beca == Estudiante.id_beca)
        .outerjoin(matricula, and_(
            matricula.c.id_ingreso == ingreso.c.id_ingreso,
            matricula.c.fila == 1,
        ))
    ).subquery("opciones_estudiantes")
    valores = {}
    for nombre in expresiones:
        valores[nombre] = [
            {
                "valor": valor,
                "texto": _formatear_periodo(valor)
                if nombre in ("periodo", "periodo_ingreso") else str(valor),
            }
            for (valor,) in db.session.execute(
                select(from_stmt.c[nombre]).distinct().order_by(from_stmt.c[nombre])
            ).all()
            if valor is not None and str(valor).strip()
        ]
    return jsonify({
        "dimensiones": [
            {"valor": clave, "texto": etiqueta}
            for clave, (etiqueta, _) in DIMENSIONES.items()
        ],
        "metricas": [
            {"valor": clave, "texto": etiqueta}
            for clave, etiqueta in METRICAS.items()
        ],
        "variables": [
            {"valor": clave, "texto": etiqueta}
            for clave, (etiqueta, _) in VARIABLES_NUMERICAS.items()
        ],
        "filtros": valores,
    })


@analisis_bp.post("/tabla")
def generar_tabla():
    configuracion = request.get_json(silent=True) or {}
    if not isinstance(configuracion, dict):
        return jsonify({"error": "La configuración debe ser un objeto JSON."}), 400
    try:
        return jsonify(_calcular(configuracion))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        db.session.rollback()
        raise


@analisis_bp.get("/reportes")
def listar_reportes():
    reportes = ReporteAnalisis.query.order_by(
        ReporteAnalisis.actualizado_en.desc()
    ).limit(200).all()
    return jsonify({"reportes": [_serializar_reporte(reporte) for reporte in reportes]})


@analisis_bp.post("/reportes")
def guardar_reporte():
    cuerpo = request.get_json(silent=True) or {}
    if not isinstance(cuerpo, dict):
        return jsonify({"error": "El reporte debe enviarse como un objeto JSON."}), 400
    nombre = str(cuerpo.get("nombre") or "").strip()
    tipo = str(cuerpo.get("tipo") or "tabla").strip()
    configuracion = cuerpo.get("configuracion")
    if not nombre or len(nombre) > 160:
        return jsonify({"error": "El nombre es obligatorio y debe tener hasta 160 caracteres."}), 400
    if tipo not in ("tabla", "grafico", "resumen"):
        return jsonify({"error": "El tipo de reporte no es válido."}), 400
    if not isinstance(configuracion, dict):
        return jsonify({"error": "La configuración del análisis es obligatoria."}), 400
    try:
        resultado = _calcular(configuracion)
        reporte = ReporteAnalisis(
            nombre=nombre,
            tipo=tipo,
            configuracion=configuracion,
            resultado=resultado,
        )
        db.session.add(reporte)
        db.session.commit()
        return jsonify(_serializar_reporte(reporte, True)), 201
    except ValueError as error:
        db.session.rollback()
        return jsonify({"error": str(error)}), 400
    except Exception:
        db.session.rollback()
        raise


@analisis_bp.get("/reportes/<int:id_reporte>")
def ver_reporte(id_reporte):
    reporte = db.session.get(ReporteAnalisis, id_reporte)
    if reporte is None:
        return jsonify({"error": "No se encontró el reporte solicitado."}), 404
    return jsonify(_serializar_reporte(reporte, True))


@analisis_bp.patch("/reportes/<int:id_reporte>")
def renombrar_reporte(id_reporte):
    reporte = db.session.get(ReporteAnalisis, id_reporte)
    if reporte is None:
        return jsonify({"error": "No se encontró el reporte solicitado."}), 404
    nombre = str((request.get_json(silent=True) or {}).get("nombre") or "").strip()
    if not nombre or len(nombre) > 160:
        return jsonify({"error": "El nombre es obligatorio y debe tener hasta 160 caracteres."}), 400
    reporte.nombre = nombre
    db.session.commit()
    return jsonify(_serializar_reporte(reporte))


@analisis_bp.delete("/reportes/<int:id_reporte>")
def eliminar_reporte(id_reporte):
    reporte = db.session.get(ReporteAnalisis, id_reporte)
    if reporte is None:
        return jsonify({"error": "No se encontró el reporte solicitado."}), 404
    db.session.delete(reporte)
    db.session.commit()
    return jsonify({"mensaje": "Reporte eliminado."})


@analisis_bp.get("/reportes/<int:id_reporte>/exportar")
def exportar_reporte(id_reporte):
    reporte = db.session.get(ReporteAnalisis, id_reporte)
    if reporte is None:
        return jsonify({"error": "No se encontró el reporte solicitado."}), 404
    if request.args.get("formato", "xlsx") != "xlsx":
        return jsonify({"error": "Formato no admitido. Usa xlsx."}), 400
    resultado = reporte.resultado
    datos = pd.DataFrame(resultado["filas"], columns=resultado["columnas"])
    archivo = BytesIO()
    with pd.ExcelWriter(archivo, engine="openpyxl") as writer:
        datos.to_excel(writer, sheet_name="Análisis", index=False)
        pd.DataFrame([{
            "Reporte": reporte.nombre,
            "Tipo": reporte.tipo,
            "Creado": reporte.creado_en.isoformat(),
            "Estudiantes analizados": resultado["total_registros"],
        }]).to_excel(writer, sheet_name="Metadatos", index=False)
    archivo.seek(0)
    return send_file(
        archivo,
        as_attachment=True,
        download_name=f"analisis_{reporte.id_reporte}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
