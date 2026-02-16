import logging
import math

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.osrm_client import OSRMClient
from app.services.zone_service import ZoneService

logger = logging.getLogger(__name__)


class RoutingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.osrm = OSRMClient()
        self.zone_service = ZoneService(db)

    async def car_route(
        self, origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
    ) -> dict:
        return await self.osrm.route(origin_lat, origin_lon, dest_lat, dest_lon)

    async def transit_route(
        self, origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
    ) -> dict:
        return await self.osrm.route(
            origin_lat, origin_lon, dest_lat, dest_lon, profile="foot"
        )

    async def mixed_route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_walk_km: float = 1.5,
    ) -> dict:
        """
        Calculate mixed route:
        1. Check if destination is in an SER (paid parking) zone
        2. If NOT in SER -> direct car route (free parking at destination)
        3. If IN SER -> find nearest parking outside SER boundary,
           drive there, then walk to destination
        """
        # Check if destination is in a paid parking zone
        dest_in_ser = await self.zone_service.is_in_ser_zone(dest_lat, dest_lon)

        if not dest_in_ser:
            # Destination is outside SER — direct car route, free parking
            car_result = await self.osrm.route(
                origin_lat, origin_lon, dest_lat, dest_lon
            )
            if car_result.get("routes"):
                route = car_result["routes"][0]
                return {
                    "type": "direct",
                    "message": "El destino esta fuera de zona de pago. Ruta directa en coche.",
                    "routes": [
                        {
                            "rank": 1,
                            "total_duration_seconds": route["duration_seconds"],
                            "total_distance_meters": route["distance_meters"],
                            "car_leg": route,
                            "parking_point": {
                                "lat": dest_lat,
                                "lon": dest_lon,
                                "label": "Aparcamiento libre en destino",
                            },
                            "walk_leg": None,
                        }
                    ],
                }
            return {"type": "error", "message": "No se pudo calcular la ruta.", "routes": []}

        # Destination IS in SER zone — find parking outside the zone
        candidates = await self.zone_service.find_parking_candidates(
            lat=dest_lat, lon=dest_lon, limit=5
        )

        if not candidates:
            # Fallback: provide direct car route anyway
            logger.warning("No parking candidates found, providing direct route")
            car_result = await self.osrm.route(
                origin_lat, origin_lon, dest_lat, dest_lon
            )
            if car_result.get("routes"):
                route = car_result["routes"][0]
                return {
                    "type": "direct_fallback",
                    "message": "No se encontraron zonas de aparcamiento gratuito cercanas.",
                    "routes": [
                        {
                            "rank": 1,
                            "total_duration_seconds": route["duration_seconds"],
                            "total_distance_meters": route["distance_meters"],
                            "car_leg": route,
                            "parking_point": {
                                "lat": dest_lat,
                                "lon": dest_lon,
                                "label": "Destino (zona de pago)",
                            },
                            "walk_leg": None,
                        }
                    ],
                }
            return {"type": "error", "message": "No se pudo calcular la ruta.", "routes": []}

        # For each candidate, calculate car + walk routes
        mixed_routes = []
        for candidate in candidates:
            park_lat = candidate["lat"]
            park_lon = candidate["lon"]

            try:
                # Car route: origin -> parking spot
                car_result = await self.osrm.route(
                    origin_lat, origin_lon, park_lat, park_lon, alternatives=False
                )
                # Walking route: parking spot -> destination
                walk_result = await self.osrm.route(
                    park_lat, park_lon, dest_lat, dest_lon,
                    alternatives=False, profile="foot"
                )
            except Exception as e:
                logger.warning(f"Route calculation failed for candidate: {e}")
                continue

            car_routes = car_result.get("routes", [])
            walk_routes = walk_result.get("routes", [])

            if not car_routes:
                continue

            car_leg = car_routes[0]

            if walk_routes:
                walk_leg = walk_routes[0]
                walk_distance = walk_leg["distance_meters"]

                # Skip if walking distance exceeds max
                if walk_distance > max_walk_km * 1000:
                    continue

                total_duration = car_leg["duration_seconds"] + walk_leg["duration_seconds"]
                total_distance = car_leg["distance_meters"] + walk_leg["distance_meters"]
            else:
                # Estimate walking if OSRM foot fails
                walk_distance = self._haversine_m(park_lat, park_lon, dest_lat, dest_lon)
                if walk_distance > max_walk_km * 1000:
                    continue
                walk_duration = walk_distance / 1.4  # ~5 km/h
                walk_leg = {
                    "duration_seconds": walk_duration,
                    "distance_meters": walk_distance,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [park_lon, park_lat],
                            [dest_lon, dest_lat],
                        ],
                    },
                    "instructions": [],
                }
                total_duration = car_leg["duration_seconds"] + walk_duration
                total_distance = car_leg["distance_meters"] + walk_distance

            mixed_routes.append({
                "total_duration_seconds": round(total_duration),
                "total_distance_meters": round(total_distance),
                "car_leg": car_leg,
                "parking_point": {
                    "lat": park_lat,
                    "lon": park_lon,
                    "label": candidate.get("zone_name", "Aparcamiento gratuito"),
                    "distance_to_dest_m": round(walk_distance),
                },
                "walk_leg": walk_leg,
            })

        if not mixed_routes:
            # Last resort: direct car route
            car_result = await self.osrm.route(
                origin_lat, origin_lon, dest_lat, dest_lon
            )
            if car_result.get("routes"):
                route = car_result["routes"][0]
                return {
                    "type": "direct_fallback",
                    "message": "No se encontraron rutas mixtas viables. Ruta directa.",
                    "routes": [
                        {
                            "rank": 1,
                            "total_duration_seconds": route["duration_seconds"],
                            "total_distance_meters": route["distance_meters"],
                            "car_leg": route,
                            "parking_point": {
                                "lat": dest_lat,
                                "lon": dest_lon,
                                "label": "Destino (zona de pago)",
                            },
                            "walk_leg": None,
                        }
                    ],
                }
            return {"type": "error", "message": "No se pudo calcular la ruta.", "routes": []}

        # Sort by total duration and rank top 3
        mixed_routes.sort(key=lambda r: r["total_duration_seconds"])
        for i, route in enumerate(mixed_routes[:3]):
            route["rank"] = i + 1

        return {
            "type": "mixed",
            "message": "El destino esta en zona de pago. Se sugiere aparcar en zona gratuita y caminar.",
            "routes": mixed_routes[:3],
        }

    @staticmethod
    def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate haversine distance in meters."""
        R = 6371000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
