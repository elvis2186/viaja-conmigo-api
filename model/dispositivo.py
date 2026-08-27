from config.database import db

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship


if TYPE_CHECKING:
    from models.ubicacion import Ubicacion


class Dispositivo(db.Model):

    __tablename__ = "dispositivos"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    nombre: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    identificador: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    rastreo_activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    gps_activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    ultima_comunicacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    ultima_ubicacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=db.func.now(),
        nullable=False
    )

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=db.func.now(),
        onupdate=db.func.now(),
        nullable=False
    )

    # Relación con Ubicacion
    ubicaciones: Mapped[list["Ubicacion"]] = relationship(
        "Ubicacion",
        back_populates="dispositivo",
        cascade="all, delete-orphan"
    )

    def __init__(
        self,
        nombre: str,
        identificador: str,
        rastreo_activo: bool = False,
        gps_activo: bool = False,
        activo: bool = True,
    ):
        self.nombre = nombre
        self.identificador = identificador
        self.rastreo_activo = rastreo_activo
        self.gps_activo = gps_activo
        self.activo = activo