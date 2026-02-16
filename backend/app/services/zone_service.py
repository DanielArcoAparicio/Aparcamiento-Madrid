import json
from typing import Any

from geoalchemy2.functions import ST_AsGeoJSON, ST_Intersects, ST_MakeEnvelope
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.zone import ParkingSpace, SERZone
from app.services.cache_service import cache_service

SPACE_COLORS = {
    "ser": "#f59e0b",          # Generic paid parking (amber) for low zoom
    "ser_verde": "#22c55e",
    "ser_azul": "#3b82f6",
    "ser_naranja": "#f97316",
    "ser_alta_rotacion": "#a855f7",
    "ser_rojo": "#ef4444",
    "zbedep": "#ef4444",
}


class ZoneService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _parse_bbox(self, bbox: str | None) -> tuple[float, ...] | None:
        if not bbox:
            return None
        parts = [float(x) for x in bbox.split(",")]
        if len(parts) != 4:
            return None
        return tuple(parts)

    def _apply_bbox_spaces(self, stmt, bbox: str | None):
        bbox_parsed = self._parse_bbox(bbox)
        if bbox_parsed:
            minlon, minlat, maxlon, maxlat = bbox_parsed
            stmt = stmt.where(
                ST_Intersects(
                    ParkingSpace.geometry,
                    ST_MakeEnvelope(minlon, minlat, maxlon, maxlat, 4326),
                )
            )
        return stmt

    def _apply_bbox_zones(self, stmt, bbox: str | None):
        bbox_parsed = self._parse_bbox(bbox)
        if bbox_parsed:
            minlon, minlat, maxlon, maxlat = bbox_parsed
            stmt = stmt.where(
                ST_Intersects(
                    SERZone.geometry,
                    ST_MakeEnvelope(minlon, minlat, maxlon, maxlat, 4326),
                )
            )
        return stmt

    def _build_space_feature(self, row: Any, geojson_str: str) -> dict:
        geom = json.loads(geojson_str)
        space_type = row.space_type or "ser_verde"
        return {
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "zone_code": row.zone_code,
                "space_type": space_type,
                "street_name": row.street_name,
                "num_plazas": row.num_plazas or 0,
                "color": SPACE_COLORS.get(space_type, "#6b7280"),
            },
        }

    def _build_zone_feature(self, row: Any, geojson_str: str) -> dict:
        geom = json.loads(geojson_str)
        zone_type = row.zone_type or "zbedep"
        return {
            "type": "Feature",
            "geometry": geom,
            "properties": {
                "zone_code": row.zone_code,
                "zone_name": row.zone_name,
                "zone_type": zone_type,
                "district": row.district,
                "neighborhood": row.neighborhood,
                "color": SPACE_COLORS.get(zone_type, "#ef4444"),
            },
        }

    async def get_zone_polygons(self) -> dict:
        """Get all zone polygons (SER barrio areas + ZBEDEP) for low-zoom overview."""
        async def fetch():
            stmt = select(
                SERZone, ST_AsGeoJSON(SERZone.geometry).label("geojson")
            )
            result = await self.db.execute(stmt)
            rows = result.all()
            features = [self._build_zone_feature(row[0], row[1]) for row in rows]
            return {
                "type": "FeatureCollection",
                "features": features,
                "metadata": {"total_features": len(features)},
            }

        return await cache_service.get_or_set("zones:polygons", {}, fetch)

    async def get_parking_spaces(
        self,
        space_types: list[str] | None = None,
        bbox: str | None = None,
    ) -> dict:
        """Get parking spaces (LineStrings) as GeoJSON - the real SER zones."""
        params = {"space_types": space_types, "bbox": bbox}

        async def fetch():
            stmt = select(
                ParkingSpace,
                ST_AsGeoJSON(ParkingSpace.geometry).label("geojson"),
            )

            if space_types:
                stmt = stmt.where(ParkingSpace.space_type.in_(space_types))

            stmt = self._apply_bbox_spaces(stmt, bbox)

            result = await self.db.execute(stmt)
            rows = result.all()

            features = [self._build_space_feature(row[0], row[1]) for row in rows]
            return {
                "type": "FeatureCollection",
                "features": features,
                "metadata": {"total_features": len(features)},
            }

        return await cache_service.get_or_set("spaces:all", params, fetch)

    async def get_ser_zones(
        self,
        zone_type: str | None = None,
        bbox: str | None = None,
        simplify: float | None = None,
    ) -> dict:
        """Get SER parking spaces filtered by type."""
        types = None
        if zone_type:
            types = [zone_type]
        else:
            types = ["ser_verde", "ser_azul"]
        return await self.get_parking_spaces(space_types=types, bbox=bbox)

    async def get_free_zones(self, bbox: str | None = None) -> dict:
        """No free zones in current data."""
        return {
            "type": "FeatureCollection",
            "features": [],
            "metadata": {"total_features": 0},
        }

    async def get_zbedep_zones(self) -> dict:
        async def fetch():
            stmt = select(
                SERZone, ST_AsGeoJSON(SERZone.geometry).label("geojson")
            ).where(SERZone.zone_type == "zbedep")
            result = await self.db.execute(stmt)
            rows = result.all()

            features = [self._build_zone_feature(row[0], row[1]) for row in rows]
            return {
                "type": "FeatureCollection",
                "features": features,
                "metadata": {"total_features": len(features)},
            }

        return await cache_service.get_or_set("zones:zbedep", {}, fetch)

    async def get_all_zones(
        self, types: list[str] | None = None, bbox: str | None = None
    ) -> dict:
        """Get all parking data: spaces (LineStrings) + ZBEDEP (Polygon)."""
        params = {"types": types, "bbox": bbox}

        async def fetch():
            all_features = []

            # Parking spaces (the real SER zones)
            space_types_filter = None
            if types:
                space_types_filter = [t for t in types if t != "zbedep"]

            if not types or space_types_filter:
                space_stmt = select(
                    ParkingSpace,
                    ST_AsGeoJSON(ParkingSpace.geometry).label("geojson"),
                )
                if space_types_filter:
                    space_stmt = space_stmt.where(
                        ParkingSpace.space_type.in_(space_types_filter)
                    )
                space_stmt = self._apply_bbox_spaces(space_stmt, bbox)

                result = await self.db.execute(space_stmt)
                rows = result.all()
                all_features.extend(
                    self._build_space_feature(row[0], row[1]) for row in rows
                )

            # ZBEDEP polygon
            if not types or "zbedep" in types:
                zbedep_stmt = select(
                    SERZone, ST_AsGeoJSON(SERZone.geometry).label("geojson")
                ).where(SERZone.zone_type == "zbedep")
                zbedep_stmt = self._apply_bbox_zones(zbedep_stmt, bbox)

                result = await self.db.execute(zbedep_stmt)
                rows = result.all()
                all_features.extend(
                    self._build_zone_feature(row[0], row[1]) for row in rows
                )

            return {
                "type": "FeatureCollection",
                "features": all_features,
                "metadata": {"total_features": len(all_features)},
            }

        return await cache_service.get_or_set("zones:all", params, fetch)

    async def get_zone_at_point(self, lat: float, lon: float) -> dict:
        """Check if a point is near a parking space."""
        point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)

        # Check ZBEDEP polygon first
        zbedep_stmt = select(SERZone).where(
            func.ST_Contains(SERZone.geometry, point)
        )
        result = await self.db.execute(zbedep_stmt)
        zone = result.scalar_one_or_none()
        if zone:
            return {
                "found": True,
                "zone_code": zone.zone_code,
                "zone_name": zone.zone_name,
                "zone_type": zone.zone_type,
                "color": SPACE_COLORS.get(zone.zone_type, "#ef4444"),
            }

        # Find nearest parking space
        space_stmt = (
            select(
                ParkingSpace,
                func.ST_Distance(
                    func.Geography(ParkingSpace.geometry),
                    func.Geography(point),
                ).label("distance"),
            )
            .where(
                func.ST_DWithin(
                    func.Geography(ParkingSpace.geometry),
                    func.Geography(point),
                    200,  # 200m radius
                )
            )
            .order_by("distance")
            .limit(1)
        )
        result = await self.db.execute(space_stmt)
        row = result.first()
        if row:
            space = row[0]
            space_type = space.space_type or "ser_verde"
            return {
                "found": True,
                "zone_code": space.zone_code,
                "zone_type": space_type,
                "color": SPACE_COLORS.get(space_type, "#6b7280"),
                "distance_m": round(row[1], 1),
            }

        return {"found": False}

    async def find_parking_candidates(
        self, lat: float, lon: float, limit: int = 5
    ) -> list[dict]:
        """
        Find candidate parking points outside SER zones near a destination.

        Strategy: For each SER polygon near the destination, find the closest
        point on its boundary. Those boundary points are where free parking begins.
        We offset slightly outward to ensure we're outside the zone.
        """
        import math

        point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)

        # Find SER zone polygons near destination (within ~3km)
        nearby_zones_stmt = (
            select(
                SERZone.id,
                SERZone.zone_code,
                SERZone.zone_name,
                func.ST_X(
                    func.ST_ClosestPoint(
                        func.ST_Boundary(SERZone.geometry), point
                    )
                ).label("boundary_lon"),
                func.ST_Y(
                    func.ST_ClosestPoint(
                        func.ST_Boundary(SERZone.geometry), point
                    )
                ).label("boundary_lat"),
                func.ST_X(func.ST_Centroid(SERZone.geometry)).label("centroid_lon"),
                func.ST_Y(func.ST_Centroid(SERZone.geometry)).label("centroid_lat"),
                func.ST_Distance(
                    func.Geography(SERZone.geometry),
                    func.Geography(point),
                ).label("distance_m"),
            )
            .where(SERZone.zone_type == "ser")
            .where(
                func.ST_DWithin(
                    func.Geography(SERZone.geometry),
                    func.Geography(point),
                    3000,  # 3km radius
                )
            )
            .order_by("distance_m")
            .limit(limit * 2)  # fetch extra, we'll deduplicate
        )

        result = await self.db.execute(nearby_zones_stmt)
        rows = result.all()

        candidates = []
        seen_points = set()

        for row in rows:
            b_lon = row.boundary_lon
            b_lat = row.boundary_lat
            c_lon = row.centroid_lon
            c_lat = row.centroid_lat

            # Offset slightly outward (away from zone center) ~80m
            dx = b_lon - c_lon
            dy = b_lat - c_lat
            dist = math.sqrt(dx**2 + dy**2)
            if dist > 0:
                offset = 0.0008  # ~80m at Madrid's latitude
                park_lon = b_lon + (dx / dist) * offset
                park_lat = b_lat + (dy / dist) * offset
            else:
                park_lon = b_lon
                park_lat = b_lat

            # Deduplicate close points (within ~100m)
            grid_key = (round(park_lat, 3), round(park_lon, 3))
            if grid_key in seen_points:
                continue
            seen_points.add(grid_key)

            candidates.append({
                "zone_code": row.zone_code or "",
                "zone_name": row.zone_name or f"Zona {row.zone_code}",
                "zone_type": "free_parking",
                "lat": park_lat,
                "lon": park_lon,
                "distance_to_dest_m": round(row.distance_m, 0),
            })

            if len(candidates) >= limit:
                break

        return candidates

    async def is_in_ser_zone(self, lat: float, lon: float) -> bool:
        """Check if a point is inside any SER (paid parking) zone polygon."""
        point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
        stmt = (
            select(func.count())
            .select_from(SERZone)
            .where(SERZone.zone_type == "ser")
            .where(func.ST_Contains(SERZone.geometry, point))
        )
        result = await self.db.execute(stmt)
        count = result.scalar()
        return count > 0
