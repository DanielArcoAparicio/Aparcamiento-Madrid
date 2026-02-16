from pydantic import BaseModel


class StreetSearchResult(BaseModel):
    street_code: str
    full_name: str
    district: str | None = None
    neighborhood: str | None = None
    zone_code: str | None = None
    zone_type: str | None = None
    lat: float | None = None
    lon: float | None = None
    score: float | None = None
