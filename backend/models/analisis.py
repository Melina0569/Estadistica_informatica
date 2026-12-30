from datetime import datetime

from extensions import db


class ReporteAnalisis(db.Model):
    __tablename__ = "reportes_analisis"

    id_reporte = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(160), nullable=False)
    tipo = db.Column(db.String(30), nullable=False)
    configuracion = db.Column(db.JSON, nullable=False)
    resultado = db.Column(db.JSON, nullable=False)
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)
    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
    )
