import enum

from geoalchemy2 import Geometry
from sqlalchemy import Column, Integer, String

from app.database import Base


class ZoneType(str, enum.Enum):
    SER_VERDE = "ser_verde"
    SER_AZUL = "ser_azul"
    ZBEDEP = "zbedep"
    FREE = "free"
    UNREGULATED = "unregulated"


class SERZone(Base):
    __tablename__ = "ser_zones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_code = Column(String(10), index=True)
    zone_name = Column(String(255))
    zone_type = Column(String(20), index=True)
    district = Column(String(100))
    neighborhood = Column(String(100))
    geometry = Column(Geometry("MULTIPOLYGON", srid=4326), nullable=False)


class ParkingSpace(Base):
    __tablename__ = "parking_spaces"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_code = Column(String(10), index=True)
    space_type = Column(String(20), index=True)
    street_name = Column(String(500))
    num_plazas = Column(Integer, default=0)
    geometry = Column(Geometry("LINESTRING", srid=4326), nullable=False)
