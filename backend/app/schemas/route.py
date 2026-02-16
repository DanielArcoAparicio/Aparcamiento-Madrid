from typing import Any

from pydantic import BaseModel


class RouteLeg(BaseModel):
    duration_seconds: float
    distance_meters: float
    geometry: dict[str, Any]
    instructions: list[dict[str, Any]] | None = None


class TransitStep(BaseModel):
    mode: str
    duration_seconds: float
    instruction: str
    line: str | None = None
    stops: int | None = None


class TransitLeg(BaseModel):
    duration_seconds: float
    distance_meters: float
    geometry: dict[str, Any]
    steps: list[TransitStep]


class ParkingZoneInfo(BaseModel):
    zone_code: str
    zone_type: str
    zone_name: str | None = None
    lat: float
    lon: float


class MixedRouteResult(BaseModel):
    rank: int
    total_duration_seconds: float
    total_distance_meters: float
    car_leg: RouteLeg
    parking_zone: ParkingZoneInfo
    transit_leg: TransitLeg


class RouteResponse(BaseModel):
    routes: list[RouteLeg]


class MixedRouteResponse(BaseModel):
    routes: list[MixedRouteResult]
