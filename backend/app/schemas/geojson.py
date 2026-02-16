from typing import Any

from pydantic import BaseModel


class Geometry(BaseModel):
    type: str
    coordinates: Any


class Feature(BaseModel):
    type: str = "Feature"
    geometry: Geometry
    properties: dict[str, Any]


class FeatureCollection(BaseModel):
    type: str = "FeatureCollection"
    features: list[Feature]
    metadata: dict[str, Any] | None = None
