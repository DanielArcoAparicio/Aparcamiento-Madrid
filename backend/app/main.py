from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import create_tables, engine
from app.middleware.timing import TimingMiddleware
from app.routers import health, routes, streets, zones


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield
    await engine.dispose()


app = FastAPI(
    title="MuxedRoutes API",
    description="Madrid Parking Zones and Mixed Routing",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(TimingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(zones.router, prefix="/zones", tags=["zones"])
app.include_router(streets.router, prefix="/streets", tags=["streets"])
app.include_router(routes.router, prefix="/route", tags=["routing"])
