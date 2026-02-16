from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.routing_service import RoutingService

router = APIRouter()


@router.get("/car")
async def get_car_route(
    origin_lat: float = Query(...),
    origin_lon: float = Query(...),
    dest_lat: float = Query(...),
    dest_lon: float = Query(...),
    db: AsyncSession = Depends(get_db),
):
    service = RoutingService(db)
    return await service.car_route(origin_lat, origin_lon, dest_lat, dest_lon)


@router.get("/transit")
async def get_transit_route(
    origin_lat: float = Query(...),
    origin_lon: float = Query(...),
    dest_lat: float = Query(...),
    dest_lon: float = Query(...),
    db: AsyncSession = Depends(get_db),
):
    service = RoutingService(db)
    return await service.transit_route(origin_lat, origin_lon, dest_lat, dest_lon)


@router.get("/mixed")
async def get_mixed_route(
    origin_lat: float = Query(...),
    origin_lon: float = Query(...),
    dest_lat: float = Query(...),
    dest_lon: float = Query(...),
    max_walk_km: float = Query(1.0, description="Max walking distance from parking to transit"),
    db: AsyncSession = Depends(get_db),
):
    service = RoutingService(db)
    return await service.mixed_route(
        origin_lat, origin_lon, dest_lat, dest_lon, max_walk_km
    )
