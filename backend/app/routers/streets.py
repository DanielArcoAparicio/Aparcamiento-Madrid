from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.street_service import StreetService

router = APIRouter()


@router.get("/search")
async def search_streets(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    service = StreetService(db)
    return await service.search(query=q, limit=limit)


@router.get("/{street_code}")
async def get_street_detail(
    street_code: str,
    db: AsyncSession = Depends(get_db),
):
    service = StreetService(db)
    return await service.get_detail(street_code=street_code)
