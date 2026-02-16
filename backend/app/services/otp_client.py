import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

PLAN_QUERY = """
{
  plan(
    from: {lat: %s, lon: %s}
    to: {lat: %s, lon: %s}
    transportModes: [{mode: TRANSIT}, {mode: WALK}]
    numItineraries: %d
  ) {
    itineraries {
      duration
      walkDistance
      startTime
      endTime
      legs {
        mode
        duration
        distance
        from {
          name
          lat
          lon
        }
        to {
          name
          lat
          lon
        }
        route {
          shortName
          longName
          agency {
            name
          }
        }
        legGeometry {
          points
        }
        intermediateStops {
          name
          lat
          lon
        }
      }
    }
  }
}
"""

# OTP mode → display name
MODE_NAMES = {
    "WALK": "Andando",
    "BUS": "Bus",
    "SUBWAY": "Metro",
    "RAIL": "Cercanias",
    "TRAM": "Tranvia",
    "FERRY": "Ferry",
}

# OTP mode → line color fallback
MODE_COLORS = {
    "SUBWAY": "#9333ea",
    "BUS": "#22c55e",
    "RAIL": "#f97316",
    "TRAM": "#06b6d4",
    "WALK": "#6b7280",
}


class OTPClient:
    def __init__(self):
        self.base_url = settings.otp_url

    async def plan_trip(
        self,
        from_lat: float,
        from_lon: float,
        to_lat: float,
        to_lon: float,
        num_itineraries: int = 5,
    ) -> list[dict]:
        """Query OTP for transit itineraries. Returns structured list."""
        query = PLAN_QUERY % (from_lat, from_lon, to_lat, to_lon, num_itineraries)

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    f"{self.base_url}/otp/routers/default/index/graphql",
                    json={"query": query},
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as e:
            logger.error(f"OTP request failed: {e}")
            return []

        plan = data.get("data", {}).get("plan")
        if not plan:
            logger.warning(f"OTP returned no plan: {data.get('errors', [])}")
            return []

        itineraries = []
        for itin in plan.get("itineraries", []):
            steps = []
            all_coords: list[list[float]] = []

            for leg in itin.get("legs", []):
                mode = leg.get("mode", "WALK")
                step: dict = {
                    "mode": mode,
                    "duration": leg.get("duration", 0),
                    "distance": round(leg.get("distance", 0)),
                }

                from_place = leg.get("from", {})
                to_place = leg.get("to", {})

                if mode == "WALK":
                    step["instruction"] = f"Caminar a {to_place.get('name', 'destino')}"
                else:
                    route = leg.get("route") or {}
                    step["line"] = route.get("shortName", "")
                    step["line_name"] = route.get("longName", "")
                    step["from_stop"] = from_place.get("name", "")
                    step["to_stop"] = to_place.get("name", "")
                    step["color"] = MODE_COLORS.get(mode, "#6b7280")
                    intermediate = leg.get("intermediateStops") or []
                    step["num_stops"] = len(intermediate) + 1

                # Decode leg geometry
                leg_geom = leg.get("legGeometry", {})
                if leg_geom.get("points"):
                    decoded = _decode_polyline(leg_geom["points"])
                    all_coords.extend([[lon, lat] for lat, lon in decoded])

                steps.append(step)

            itineraries.append({
                "duration_seconds": itin.get("duration", 0),
                "distance_meters": round(itin.get("walkDistance", 0)),
                "steps": steps,
                "geometry": {
                    "type": "LineString",
                    "coordinates": all_coords,
                },
            })

        return itineraries

    async def is_available(self) -> bool:
        """Check if OTP is reachable."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{self.base_url}/otp/")
                return response.status_code == 200
        except Exception:
            return False


def _decode_polyline(encoded: str) -> list[tuple[float, float]]:
    """Decode a Google-encoded polyline string into (lat, lon) tuples."""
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
        lat += ~(result >> 1) if result & 1 else result >> 1

        shift = 0
        result = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        lng += ~(result >> 1) if result & 1 else result >> 1

        points.append((lat / 1e5, lng / 1e5))

    return points
