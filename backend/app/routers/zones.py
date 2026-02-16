from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.zone_service import ZoneService

router = APIRouter()


@router.get("/polygons")
async def get_zone_polygons(
    db: AsyncSession = Depends(get_db),
):
    """Zone polygons for low-zoom overview: SER barrio areas + ZBEDEP."""
    service = ZoneService(db)
    return await service.get_zone_polygons()


@router.get("/ser")
async def get_ser_zones(
    zone_type: Optional[str] = Query(None, description="ser_verde or ser_azul"),
    bbox: Optional[str] = Query(None, description="minlon,minlat,maxlon,maxlat"),
    simplify: Optional[float] = Query(None, description="Geometry simplification tolerance"),
    db: AsyncSession = Depends(get_db),
):
    service = ZoneService(db)
    return await service.get_ser_zones(zone_type=zone_type, bbox=bbox, simplify=simplify)


@router.get("/free")
async def get_free_zones(
    bbox: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    service = ZoneService(db)
    return await service.get_free_zones(bbox=bbox)


@router.get("/zbedep")
async def get_zbedep_zones(
    db: AsyncSession = Depends(get_db),
):
    service = ZoneService(db)
    return await service.get_zbedep_zones()


@router.get("/all")
async def get_all_zones(
    types: Optional[str] = Query(None, description="Comma-separated: ser_verde,ser_azul,zbedep,free"),
    bbox: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    service = ZoneService(db)
    type_list = types.split(",") if types else None
    return await service.get_all_zones(types=type_list, bbox=bbox)


@router.get("/at-point")
async def get_zone_at_point(
    lat: float = Query(...),
    lon: float = Query(...),
    db: AsyncSession = Depends(get_db),
):
    service = ZoneService(db)
    return await service.get_zone_at_point(lat=lat, lon=lon)
