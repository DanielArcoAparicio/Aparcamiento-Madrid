from geoalchemy2 import Geometry
from sqlalchemy import Column, Integer, String

from app.database import Base


class ParkingMeter(Base):
    __tablename__ = "parking_meters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_code = Column(String(10), index=True)
    address = Column(String(500))
    meter_type = Column(String(100))
    geometry = Column(Geometry("POINT", srid=4326), nullable=False)
