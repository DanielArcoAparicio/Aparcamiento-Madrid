import json

from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.street import Portal, Street


class StreetService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """Fuzzy street search using pg_trgm similarity."""
        score = func.similarity(Street.full_name, query).label("score")
        stmt = (
            select(
                Street.street_code,
                Street.full_name,
                Street.district,
                Street.neighborhood,
                Street.zone_code,
                score,
            )
            .where(
                func.unaccent(func.lower(Street.full_name)).op("%")(
                    func.unaccent(func.lower(query))
                )
                | func.unaccent(func.lower(Street.full_name)).ilike(
                    func.unaccent(func.lower(f"%{query}%"))
                )
            )
            .order_by(score.desc())
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        results = []
        for row in rows:
            results.append({
                "street_code": row.street_code,
                "full_name": (row.full_name or "").strip(),
                "district": row.district,
                "neighborhood": row.neighborhood,
                "zone_code": row.zone_code,
                "score": round(row.score, 3) if row.score else None,
            })

        return results

    async def get_detail(self, street_code: str) -> dict:
        """Get street detail with all portals as GeoJSON."""
        street_stmt = select(Street).where(Street.street_code == street_code)
        street_result = await self.db.execute(street_stmt)
        street = street_result.scalar_one_or_none()

        if not street:
            return {"error": "Street not found"}

        portal_stmt = select(
            Portal, ST_AsGeoJSON(Portal.geometry).label("geojson")
        ).where(Portal.street_code == street_code)

        portal_result = await self.db.execute(portal_stmt)
        portal_rows = portal_result.all()

        features = []
        for row in portal_rows:
            portal = row[0]
            geom = json.loads(row[1])
            features.append({
                "type": "Feature",
                "geometry": geom,
                "properties": {
                    "number": portal.number,
                    "qualifier": portal.qualifier,
                    "zone_code": portal.zone_code,
                    "postal_code": portal.postal_code,
                },
            })

        return {
            "street_code": street.street_code,
            "full_name": street.full_name,
            "street_class": street.street_class,
            "district": street.district,
            "neighborhood": street.neighborhood,
            "portals": {
                "type": "FeatureCollection",
                "features": features,
            },
        }
