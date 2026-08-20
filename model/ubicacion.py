from config.database import db
from datetime import datetime
from sqlalchemy import BigInteger, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

class Ubicacion(db.Model):

    __tablename__ = "ubicaciones"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    dispositivo_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    latitud: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    longitud: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    velocidad: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    precision_gps: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=db.func.now(),
        nullable=False
    )
    
    def __init__(
        self,
        dispositivo_id: str,
        latitud: float,
        longitud: float,
        velocidad: float | None = None,
        precision_gps: float | None = None,
    ):
        self.dispositivo_id = dispositivo_id
        self.latitud = latitud
        self.longitud = longitud
        self.velocidad = velocidad
        self.precision_gps = precision_gps