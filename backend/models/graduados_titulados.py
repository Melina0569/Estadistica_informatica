
from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    Identity,
    Date,
    String,
    Integer,
    Numeric,
    CHAR
)

from backend.extensions import db


# ==========================================================
# 1. FACULTAD
# ==========================================================

class Facultad(db.Model):
    __tablename__ = "facultad"

    id_facultad = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    nomb_facultad = db.Column(
        String(120),
        nullable=False,
        unique=True
    )

    programas = db.relationship(
        "Programa",
        back_populates="facultad"
    )


# ==========================================================
# 2. PROGRAMA
# ==========================================================

class Programa(db.Model):
    __tablename__ = "programa"

    id_programa = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    id_facultad = db.Column(
        Integer,
        ForeignKey("facultad.id_facultad"),
        nullable=False
    )

    nombre_programa = db.Column(
        String(150),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "nombre_programa",
            "id_facultad",
            name="uq_programa_nombre_facultad"
        ),
    )

    facultad = db.relationship(
        "Facultad",
        back_populates="programas"
    )

    especialidades = db.relationship(
        "Especialidad",
        back_populates="programa"
    )

    registros = db.relationship(
        "Registro",
        back_populates="programa"
    )


# ==========================================================
# 3. ESPECIALIDAD
# ==========================================================

class Especialidad(db.Model):
    __tablename__ = "especialidad"

    id_especialidad = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    id_programa = db.Column(
        Integer,
        ForeignKey("programa.id_programa"),
        nullable=False
    )

    especialidad_nombre = db.Column(
        String(100),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "id_especialidad",
            "id_programa",
            name="uq_especialidad_programa"
        ),
    )

    programa = db.relationship(
        "Programa",
        back_populates="especialidades"
    )


# ==========================================================
# 4. GRADO_TITULO
# ==========================================================

class GradoTitulo(db.Model):
    __tablename__ = "grado_titulo"

    id_grado_titulo = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    grado = db.Column(
        String(150),
        nullable=False,
        unique=True
    )

    registros = db.relationship(
        "Registro",
        back_populates="grado_titulo"
    )


# ==========================================================
# 5. MODALIDAD_OBTENCION
# ==========================================================

class ModalidadObtencion(db.Model):
    __tablename__ = "modalidad_obtencion"

    id_modalidad_obtencion = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    nombre_modalidad = db.Column(
        String(60),
        nullable=False,
        unique=True
    )

    registros = db.relationship(
        "Registro",
        back_populates="modalidad_obtencion"
    )


# ==========================================================
# 6. PERSONA
# ==========================================================

class Persona(db.Model):
    __tablename__ = "persona"

    id_persona = db.Column(
        String(15),
        primary_key=True,
        nullable=False
    )

    tipo_doc = db.Column(
        String(30),
        nullable=False
    )

    apellido_pat = db.Column(
        String(40),
        nullable=False
    )

    apellido_mat = db.Column(
        String(40),
        nullable=True
    )

    nombres = db.Column(
        String(80),
        nullable=False
    )

    sexo = db.Column(
        CHAR(1),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "sexo IN ('M', 'F')",
            name="ck_persona_sexo"
        ),
    )

    registros = db.relationship(
        "Registro",
        back_populates="persona"
    )


# ==========================================================
# 7. REGISTRO
# ==========================================================

class Registro(db.Model):
    __tablename__ = "registro"

    id_registro = db.Column(
        Integer,
        Identity(always=True),
        primary_key=True
    )

    id_persona = db.Column(
        String(15),
        ForeignKey("persona.id_persona"),
        nullable=False
    )

    id_programa = db.Column(
        Integer,
        ForeignKey("programa.id_programa"),
        nullable=False
    )

    id_especialidad = db.Column(
        Integer,
        nullable=True
    )

    id_grado_titulo = db.Column(
        Integer,
        ForeignKey("grado_titulo.id_grado_titulo"),
        nullable=False
    )

    id_modalidad_obtencion = db.Column(
        Integer,
        ForeignKey("modalidad_obtencion.id_modalidad_obtencion"),
        nullable=True
    )

    cod_alumno = db.Column(
        String(15),
        nullable=True
    )

    primera_matricula = db.Column(
        Date,
        nullable=True
    )

    modalidad_sustentacion = db.Column(
        String(15),
        nullable=True
    )

    modalidad_estudio = db.Column(
        String(15),
        nullable=True
    )

    promedio_ponderado = db.Column(
        Numeric(5, 2),
        nullable=True
    )

    resolucion = db.Column(
        String(40),
        nullable=True
    )

    anio_ingreso = db.Column(
        Integer,
        nullable=True
    )

    egreso = db.Column(
        Date,
        nullable=True
    )

    emision_diploma = db.Column(
        Date,
        nullable=True
    )

    __table_args__ = (

        # Especialidad correspondiente al programa
        ForeignKeyConstraint(
            ["id_especialidad", "id_programa"],
            [
                "especialidad.id_especialidad",
                "especialidad.id_programa"
            ],
            name="fk_registro_esp_prog"
        ),

        # Evitar registros duplicados
        UniqueConstraint(
            "id_persona",
            "id_programa",
            "id_grado_titulo",
            name="uq_registro"
        ),

        # Validar modalidad de sustentación
        CheckConstraint(
            "modalidad_sustentacion IS NULL OR "
            "modalidad_sustentacion IN ('PRESENCIAL', 'VIRTUAL')",
            name="ck_registro_modalidad_sustentacion"
        ),

        # Validar modalidad de estudio
        CheckConstraint(
            "modalidad_estudio IS NULL OR "
            "modalidad_estudio IN ('PRESENCIAL', 'SEMIPRESENCIAL')",
            name="ck_registro_modalidad_estudio"
        ),
    )

    persona = db.relationship(
        "Persona",
        back_populates="registros"
    )

    programa = db.relationship(
        "Programa",
        back_populates="registros"
    )

    grado_titulo = db.relationship(
        "GradoTitulo",
        back_populates="registros"
    )

    modalidad_obtencion = db.relationship(
        "ModalidadObtencion",
        back_populates="registros"
    )
