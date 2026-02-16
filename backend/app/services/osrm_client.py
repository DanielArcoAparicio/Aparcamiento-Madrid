import logging
import math

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class OSRMClient:
    def __init__(self):
        self.car_url = settings.osrm_url
        self.foot_url = settings.osrm_foot_url

    async def route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        alternatives: bool = True,
        profile: str = "driving",
    ) -> dict:
        """Get route from OSRM. Profile can be 'driving' or 'foot'."""
        base_url = self.foot_url if profile == "foot" else self.car_url
        osrm_profile = "foot" if profile == "foot" else "driving"

        coords = f"{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
        url = f"{base_url}/route/v1/{osrm_profile}/{coords}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "true",
            "alternatives": str(alternatives).lower(),
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

            if data.get("code") != "Ok":
                logger.warning(f"OSRM returned code: {data.get('code')} for {profile}")
                if profile == "foot":
                    return self._fallback_walk_route(
                        origin_lat, origin_lon, dest_lat, dest_lon
                    )
                return {"routes": []}

            routes = []
            for route in data.get("routes", []):
                routes.append({
                    "duration_seconds": route["duration"],
                    "distance_meters": route["distance"],
                    "geometry": route["geometry"],
                    "instructions": [
                        {
                            "type": step.get("maneuver", {}).get("type", ""),
                            "instruction": step.get("name", ""),
                            "distance": step.get("distance", 0),
                            "duration": step.get("duration", 0),
                        }
                        for leg in route.get("legs", [])
                        for step in leg.get("steps", [])
                    ],
                })

            return {"routes": routes}

        except Exception as e:
            logger.error(f"OSRM request failed ({profile}): {e}")
            if profile == "foot":
                return self._fallback_walk_route(
                    origin_lat, origin_lon, dest_lat, dest_lon
                )
            raise

    async def nearest(self, lat: float, lon: float, profile: str = "driving") -> dict | None:
        """Find nearest road point."""
        base_url = self.foot_url if profile == "foot" else self.car_url
        osrm_profile = "foot" if profile == "foot" else "driving"
        url = f"{base_url}/nearest/v1/{osrm_profile}/{lon},{lat}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    waypoints = data.get("waypoints", [])
                    if waypoints:
                        loc = waypoints[0]["location"]
                        return {"lon": loc[0], "lat": loc[1]}
        except Exception as e:
            logger.warning(f"OSRM nearest failed: {e}")
        return None

    @staticmethod
    def _fallback_walk_route(
        origin_lat: float, origin_lon: float,
        dest_lat: float, dest_lon: float,
    ) -> dict:
        """Generate a simple walking route when OSRM foot is unavailable."""
        R = 6371000
        phi1, phi2 = math.radians(origin_lat), math.radians(dest_lat)
        dphi = math.radians(dest_lat - origin_lat)
        dlambda = math.radians(dest_lon - origin_lon)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        distance = R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        # Walking speed ~4.5 km/h = 1.25 m/s
        duration = distance / 1.25

        # Create intermediate points for a more realistic-looking route
        # Add slight offsets to simulate following streets
        mid_lat = (origin_lat + dest_lat) / 2
        mid_lon = (origin_lon + dest_lon) / 2
        # Offset perpendicular to the route
        offset = 0.0003  # small perpendicular offset
        dx = dest_lon - origin_lon
        dy = dest_lat - origin_lat

        coords = [
            [origin_lon, origin_lat],
            [origin_lon + dx * 0.3, origin_lat + dy * 0.3 + offset],
            [mid_lon, mid_lat],
            [origin_lon + dx * 0.7, origin_lat + dy * 0.7 - offset],
            [dest_lon, dest_lat],
        ]

        return {
            "routes": [
                {
                    "duration_seconds": round(duration),
                    "distance_meters": round(distance),
                    "geometry": {
                        "type": "LineString",
                        "coordinates": coords,
                    },
                    "instructions": [
                        {
                            "type": "depart",
                            "instruction": "Caminar hacia el destino",
                            "distance": round(distance),
                            "duration": round(duration),
                        }
                    ],
                }
            ]
        }
