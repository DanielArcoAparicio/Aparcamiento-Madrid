"""Load processed data into PostGIS database."""

import logging

import geopandas as gpd
import pandas as pd
from geoalchemy2 import Geometry
from shapely.geometry import Point
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)


def get_sync_engine():
    import os
    url = os.environ.get(
        "DATABASE_URL_SYNC",
        "postgresql+psycopg2://muxed:muxed_dev_2026@db:5432/muxedroutes",
    )
    return create_engine(url)


def load_zones(zone_gdf: gpd.GeoDataFrame) -> int:
    """Load zone polygons into ser_zones table."""
    logger.info(f"Loading {len(zone_gdf)} zones into PostGIS")
    engine = get_sync_engine()

    # Clear existing data
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE ser_zones RESTART IDENTITY CASCADE"))

    # Ensure correct CRS
    if zone_gdf.crs is None:
        zone_gdf = zone_gdf.set_crs("EPSG:4326")
    elif zone_gdf.crs.to_epsg() != 4326:
        zone_gdf = zone_gdf.to_crs("EPSG:4326")

    # Write to PostGIS
    zone_gdf.to_postgis(
        "ser_zones",
        engine,
        if_exists="append",
        index=False,
        dtype={"geometry": Geometry("MULTIPOLYGON", srid=4326)},
    )

    logger.info(f"Loaded {len(zone_gdf)} zones")
    return len(zone_gdf)


def load_portals(portals_df: pd.DataFrame) -> int:
    """Load portal points into portals table."""
    logger.info(f"Loading {len(portals_df)} portals into PostGIS")
    engine = get_sync_engine()

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE portals RESTART IDENTITY CASCADE"))

    # Create GeoDataFrame from lat/lon
    from shapely.geometry import Point

    portals_gdf = gpd.GeoDataFrame(
        portals_df,
        geometry=[Point(lon, lat) for lon, lat in zip(portals_df["lon"], portals_df["lat"])],
        crs="EPSG:4326",
    )

    # Select columns to match table schema
    cols_to_keep = [
        "street_code", "street_name", "number", "qualifier",
        "postal_code", "district", "neighborhood", "zone_code", "geometry",
    ]
    cols_available = [c for c in cols_to_keep if c in portals_gdf.columns]
    portals_gdf = portals_gdf[cols_available]

    portals_gdf.to_postgis(
        "portals",
        engine,
        if_exists="append",
        index=False,
        dtype={"geometry": Geometry("POINT", srid=4326)},
    )

    logger.info(f"Loaded {len(portals_gdf)} portals")
    return len(portals_gdf)


def load_streets(portals_df: pd.DataFrame) -> int:
    """Extract unique streets from portals and load into streets table."""
    logger.info("Extracting unique streets from portals")
    engine = get_sync_engine()

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE streets RESTART IDENTITY CASCADE"))

    # Build unique streets
    street_cols = ["street_code", "street_name", "street_class", "district", "neighborhood"]
    available = [c for c in street_cols if c in portals_df.columns]

    if "street_code" not in available:
        logger.warning("No street_code column in portals data")
        return 0

    streets = portals_df[available].drop_duplicates(subset=["street_code"]).copy()

    # Build full_name
    if "street_class" in streets.columns and "street_name" in streets.columns:
        streets["full_name"] = (
            streets["street_class"].fillna("") + " " + streets["street_name"].fillna("")
        ).str.strip()
    elif "street_name" in streets.columns:
        streets["full_name"] = streets["street_name"]
    else:
        streets["full_name"] = "Unknown"

    streets.to_sql("streets", engine, if_exists="append", index=False)
    logger.info(f"Loaded {len(streets)} unique streets")
    return len(streets)


def create_spatial_indexes():
    """Create or recreate spatial and text indexes."""
    logger.info("Creating spatial and text indexes")
    engine = get_sync_engine()

    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_ser_zones_geom ON ser_zones USING GIST (geometry)",
        "CREATE INDEX IF NOT EXISTS idx_portals_geom ON portals USING GIST (geometry)",
        "CREATE INDEX IF NOT EXISTS idx_parking_spaces_geom ON parking_spaces USING GIST (geometry)",
        "CREATE INDEX IF NOT EXISTS idx_parking_meters_geom ON parking_meters USING GIST (geometry)",
        "DROP INDEX IF EXISTS idx_streets_name_trgm",
        "CREATE INDEX idx_streets_name_trgm ON streets USING GIN (full_name gin_trgm_ops)",
    ]

    with engine.begin() as conn:
        for idx_sql in indexes:
            try:
                conn.execute(text(idx_sql))
                logger.info(f"Executed: {idx_sql[:60]}...")
            except Exception as e:
                logger.warning(f"Index creation warning: {e}")

    # Analyze tables for query optimizer
    with engine.begin() as conn:
        for table in ["ser_zones", "portals", "streets", "parking_spaces", "parking_meters"]:
            conn.execute(text(f"ANALYZE {table}"))

    logger.info("Spatial indexes created and tables analyzed")
