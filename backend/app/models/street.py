from geoalchemy2 import Geometry
from sqlalchemy import Column, Integer, String

from app.database import Base


class Street(Base):
    __tablename__ = "streets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    street_code = Column(String(10), index=True)
    street_class = Column(String(50))
    street_particle = Column(String(20))
    street_name = Column(String(255))
    full_name = Column(String(500), index=True)
    zone_code = Column(String(10), index=True)
    district = Column(String(100))
    neighborhood = Column(String(100))


class StreetSegment(Base):
    __tablename__ = "street_segments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    street_code = Column(String(10), index=True)
    range_type = Column(String(10))
    range_start = Column(Integer)
    range_end = Column(Integer)
    zone_code = Column(String(10), index=True)
    postal_code = Column(String(10))
    geometry = Column(Geometry("LINESTRING", srid=4326))


class Portal(Base):
    __tablename__ = "portals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    street_code = Column(String(10), index=True)
    street_name = Column(String(500))
    number = Column(Integer)
    qualifier = Column(String(5))
    postal_code = Column(String(10))
    district = Column(String(100))
    neighborhood = Column(String(100))
    zone_code = Column(String(10), index=True)
    geometry = Column(Geometry("POINT", srid=4326), nullable=False)
