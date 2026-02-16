from pydantic import BaseModel


class ZoneProperties(BaseModel):
    zone_code: str
    zone_name: str | None = None
    zone_type: str
    district: str | None = None
    neighborhood: str | None = None
    color: str


class ZoneAtPointResponse(BaseModel):
    found: bool
    zone_code: str | None = None
    zone_name: str | None = None
    zone_type: str | None = None
    color: str | None = None
