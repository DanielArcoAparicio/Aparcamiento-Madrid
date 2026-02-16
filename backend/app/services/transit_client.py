import httpx

from app.config import settings


class TransitClient:
    def __init__(self):
        self.api_key = settings.transit_api_key

    async def route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
    ) -> dict:
        """Get transit route via Google Directions API."""
        if not self.api_key:
            return self._mock_transit_route(origin_lat, origin_lon, dest_lat, dest_lon)

        url = "https://maps.googleapis.com/maps/api/directions/json"
        params = {
            "origin": f"{origin_lat},{origin_lon}",
            "destination": f"{dest_lat},{dest_lon}",
            "mode": "transit",
            "alternatives": "true",
            "key": self.api_key,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        if data.get("status") != "OK":
            return {"error": data.get("status"), "routes": []}

        routes = []
        for route in data.get("routes", []):
            leg = route["legs"][0]
            steps = []
            coords = []

            for step in leg.get("steps", []):
                travel_mode = step.get("travel_mode", "WALKING").lower()
                step_info = {
                    "mode": travel_mode,
                    "duration_seconds": step["duration"]["value"],
                    "instruction": step.get("html_instructions", ""),
                }

                if "transit_details" in step:
                    td = step["transit_details"]
                    step_info["line"] = td.get("line", {}).get("short_name", "")
                    step_info["stops"] = td.get("num_stops", 0)

                steps.append(step_info)

                if "polyline" in step:
                    # Decode polyline and add to coords
                    decoded = self._decode_polyline(step["polyline"]["points"])
                    coords.extend(decoded)

            routes.append({
                "duration_seconds": leg["duration"]["value"],
                "distance_meters": leg["distance"]["value"],
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[lon, lat] for lat, lon in coords],
                },
                "steps": steps,
            })

        return {"routes": routes}

    def _mock_transit_route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
    ) -> dict:
        """Return a mock transit route when no API key is configured."""
        import math

        dx = dest_lon - origin_lon
        dy = dest_lat - origin_lat
        distance = math.sqrt(dx**2 + dy**2) * 111000  # rough meters
        duration = distance / 5.0  # ~18 km/h average transit speed

        return {
            "routes": [
                {
                    "duration_seconds": duration,
                    "distance_meters": distance,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [origin_lon, origin_lat],
                            [(origin_lon + dest_lon) / 2, (origin_lat + dest_lat) / 2],
                            [dest_lon, dest_lat],
                        ],
                    },
                    "steps": [
                        {
                            "mode": "walking",
                            "duration_seconds": 300,
                            "instruction": "Walk to nearest stop",
                        },
                        {
                            "mode": "transit",
                            "duration_seconds": duration - 600,
                            "instruction": "Take public transit",
                            "line": "Mock",
                            "stops": 5,
                        },
                        {
                            "mode": "walking",
                            "duration_seconds": 300,
                            "instruction": "Walk to destination",
                        },
                    ],
                }
            ]
        }

    @staticmethod
    def _decode_polyline(encoded: str) -> list[tuple[float, float]]:
        """Decode a Google Maps encoded polyline string."""
        points = []
        index = 0
        lat = 0
        lng = 0

        while index < len(encoded):
            shift = 0
            result = 0
            while True:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            lat += (~(result >> 1) if result & 1 else result >> 1)

            shift = 0
            result = 0
            while True:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            lng += (~(result >> 1) if result & 1 else result >> 1)

            points.append((lat / 1e5, lng / 1e5))

        return points
