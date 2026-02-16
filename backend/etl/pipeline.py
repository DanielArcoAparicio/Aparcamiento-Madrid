"""ETL Pipeline Orchestrator.

Downloads Madrid open data, processes it, and loads into PostGIS.
Run with: python -m etl.pipeline
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from geoalchemy2 import Geometry
from pyproj import Transformer
from shapely import force_2d
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, shape
from shapely.ops import unary_union
from sqlalchemy import create_engine, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

RAW_DIR = Path("/app/data/raw")

# UTM ETRS89 Zone 30 -> WGS84
_transformer = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)


def get_engine():
    url = os.environ.get(
        "DATABASE_URL_SYNC",
        "postgresql+psycopg2://muxed:muxed_dev_2026@db:5432/muxedroutes",
    )
    return create_engine(url)


def utm_to_wgs84(x: float, y: float) -> tuple[float, float]:
    lon, lat = _transformer.transform(x, y)
    return lon, lat


def parse_utm_coord(s: str) -> float:
    """Parse UTM coordinate string like '439608,1908' (comma as decimal)."""
    return float(str(s).replace(",", "."))


# ── Phase 2: Load zone polygons from GeoJSON ────────────────────

def load_zone_polygons() -> gpd.GeoDataFrame:
    filepath = RAW_DIR / "zonas-ser.geojson"
    logger.info(f"Loading zone polygons from {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    records = []
    for feature in data["features"]:
        props = feature["properties"]
        zona = str(props.get("zona", ""))

        # Skip the non-SER polygon (zona="--")
        if zona == "--" or not zona.strip("-").isdigit():
            logger.info(f"Skipping non-SER polygon: zona='{zona}'")
            continue

        geom = force_2d(shape(feature["geometry"]))
        if isinstance(geom, Polygon):
            geom = MultiPolygon([geom])

        records.append({
            "zone_code": zona.zfill(3),
            "zone_name": props.get("name", f"Zona {zona}"),
            "district": props.get("NOMDIS", None),
            "neighborhood": props.get("NOMBAR", None),
            "zone_type": "ser_verde",  # default, will be reclassified
            "geometry": geom,
        })

    gdf = gpd.GeoDataFrame(records, crs="EPSG:4326")
    logger.info(f"Loaded {len(gdf)} SER zone polygons (excluded non-SER)")
    return gdf


# ── Phase 3: Classify zones verde/azul using plazas CSV colors ──
#
# In Madrid's SER system:
# - District 01 (Centro): only green (resident) spaces -> ser_verde
# - All other districts: mix of green + blue spaces -> ser_azul
# A zone is ser_azul if it has ANY blue (general public) parking spaces.
# A zone is ser_verde if it has ONLY green (resident-only) spaces.

def classify_zones(zone_gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    filepath = RAW_DIR / "plazas-ser.csv"
    if not filepath.exists():
        logger.warning("plazas-ser.csv not found, all zones default to ser_verde")
        return zone_gdf

    logger.info(f"Classifying zones using {filepath}")
    df = pd.read_csv(filepath, sep=";", dtype=str, encoding="latin-1", on_bad_lines="skip")
    df.columns = df.columns.str.strip().str.strip('"')

    if "color" not in df.columns:
        logger.warning("No 'color' column in plazas CSV")
        return zone_gdf

    # Extract color name: "077214010 Verde" -> "verde", "043000255 Azul" -> "azul"
    df["color_name"] = df["color"].str.extract(r"(Verde|Azul)", expand=False)
    df["color_name"] = df["color_name"].str.lower().fillna("other")

    # Derive CSV barrio key: "03-01 PACÍFICO" -> "0301"
    df["distrito_num"] = df["distrito"].str.extract(r"^(\d+)", expand=False).str.strip()
    df["barrio_num"] = df["barrio"].str.extract(r"^\d+-(\d+)", expand=False).str.strip()
    df["barrio_key"] = df["distrito_num"].str.zfill(2) + df["barrio_num"].str.zfill(2)

    # Count azul plazas per barrio_key
    azul_per_barrio = (
        df[df["color_name"] == "azul"]
        .groupby("barrio_key")
        .size()
    )
    logger.info(f"Barrios with azul plazas: {len(azul_per_barrio)}")

    # Build mapping: GeoJSON zone uses CODDIS+CODBAR -> CSV barrio_key
    # GeoJSON: CODDIS=3, CODBAR=1 -> barrio_key="0301"
    # We stored CODDIS/CODBAR when loading zone polygons via district_code/barrio_code
    # But we need to read them from the source GeoJSON again
    geojson_path = RAW_DIR / "zonas-ser.geojson"
    with open(geojson_path, "r", encoding="utf-8") as f:
        geojson_data = json.load(f)

    zona_to_barrio_key = {}
    for feat in geojson_data["features"]:
        props = feat["properties"]
        zona = str(props.get("zona", ""))
        if zona == "--":
            continue
        coddis = str(props.get("CODDIS", "")).strip().zfill(2)
        codbar = str(props.get("CODBAR", "")).strip().zfill(2)
        barrio_key = coddis + codbar
        zona_to_barrio_key[zona.zfill(3)] = barrio_key

    # Classify: zones with any azul plazas -> ser_azul, otherwise -> ser_verde
    for idx, row in zone_gdf.iterrows():
        zc = row["zone_code"]
        barrio_key = zona_to_barrio_key.get(zc)
        if barrio_key and barrio_key in azul_per_barrio.index:
            azul_count = azul_per_barrio[barrio_key]
            zone_gdf.at[idx, "zone_type"] = "ser_azul"
            logger.debug(f"Zone {zc} -> {barrio_key}: {azul_count} azul plazas -> ser_azul")
        else:
            zone_gdf.at[idx, "zone_type"] = "ser_verde"

    verde_count = (zone_gdf["zone_type"] == "ser_verde").sum()
    azul_count = (zone_gdf["zone_type"] == "ser_azul").sum()
    logger.info(f"Classification: {verde_count} ser_verde (residents only), {azul_count} ser_azul (mixed verde+azul)")
    return zone_gdf


# ── Phase 4: ZBEDEP zone ────────────────────────────────────────

def create_zbedep_zone() -> gpd.GeoDataFrame:
    """Load ZBEDEP boundary from official Madrid Geoportal shapefile."""
    zbedep_file = RAW_DIR / "zbedep_real.geojson"
    if zbedep_file.exists():
        logger.info(f"Loading real ZBEDEP boundary from {zbedep_file}")
        with open(zbedep_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        geom = force_2d(shape(data["features"][0]["geometry"]))
        if isinstance(geom, Polygon):
            geom = MultiPolygon([geom])
        logger.info(f"ZBEDEP polygon has {len(geom.geoms[0].exterior.coords)} vertices")
    else:
        logger.warning("zbedep_real.geojson not found, using approximate polygon")
        coords = [
            (-3.7136, 40.4280), (-3.7050, 40.4310), (-3.6980, 40.4300),
            (-3.6920, 40.4260), (-3.6880, 40.4200), (-3.6900, 40.4130),
            (-3.6950, 40.4100), (-3.7050, 40.4100), (-3.7130, 40.4150),
            (-3.7160, 40.4220), (-3.7136, 40.4280),
        ]
        geom = MultiPolygon([Polygon(coords)])

    return gpd.GeoDataFrame(
        [{
            "zone_code": "ZBEDEP",
            "zone_name": "Madrid 360 (ZBEDEP)",
            "zone_type": "zbedep",
            "district": "Centro",
            "neighborhood": None,
            "geometry": geom,
        }],
        crs="EPSG:4326",
    )


# ── Phase 5: Load parking objects ────────────────────────────────

def load_parking_objects(zone_gdf: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    filepath = RAW_DIR / "objects-ser.geojson"
    if not filepath.exists():
        logger.warning("objects-ser.geojson not found")
        return gpd.GeoDataFrame(), gpd.GeoDataFrame()

    logger.info(f"Loading parking objects from {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Map GeoJSON Color -> our space_type
    color_map = {
        "Verde": "ser_verde",
        "Azul": "ser_azul",
        "Naranja": "ser_naranja",
        "Alta Rotación": "ser_alta_rotacion",
        "Rojo": "ser_rojo",
    }

    meters = []
    spaces = []
    for feature in data["features"]:
        props = feature["properties"]
        geom = force_2d(shape(feature["geometry"]))
        zone_code = str(props.get("zona", "")).zfill(3)

        if geom.geom_type == "Point":
            meters.append({
                "zone_code": zone_code,
                "address": props.get("CALLE", ""),
                "meter_type": "parquimetro",
                "geometry": geom,
            })
        elif geom.geom_type == "LineString":
            raw_color = props.get("Color", "Verde")
            space_type = color_map.get(raw_color, "ser_verde")
            spaces.append({
                "zone_code": zone_code,
                "street_name": props.get("CALLE", ""),
                "space_type": space_type,
                "num_plazas": props.get("Res_NumPla", 0),
                "geometry": geom,
            })

    meters_gdf = gpd.GeoDataFrame(meters, crs="EPSG:4326") if meters else gpd.GeoDataFrame()
    spaces_gdf = gpd.GeoDataFrame(spaces, crs="EPSG:4326") if spaces else gpd.GeoDataFrame()
    logger.info(f"Loaded {len(meters_gdf)} parking meters, {len(spaces_gdf)} parking spaces")
    return meters_gdf, spaces_gdf


# ── Phase 6: Streets from SER CSV ────────────────────────────────

def load_streets_from_ser() -> pd.DataFrame:
    filepath = RAW_DIR / "zona-ser.csv"
    if not filepath.exists():
        logger.warning("zona-ser.csv not found")
        return pd.DataFrame()

    logger.info(f"Loading streets from {filepath}")
    df = pd.read_csv(filepath, sep=";", dtype=str, encoding="latin-1", on_bad_lines="skip")
    df.columns = df.columns.str.strip().str.strip('"')

    col_map = {}
    for col in df.columns:
        cl = col.lower()
        if "codigo" in cl and "via" in cl:
            col_map["street_code"] = col
        elif "clase" in cl and "via" in cl:
            col_map["street_class"] = col
        elif "particula" in cl:
            col_map["street_particle"] = col
        elif "nombre" in cl and "via" in cl:
            col_map["street_name"] = col
        elif "zona" in cl and "s" in cl and "e" in cl and "r" in cl:
            col_map["zone_code"] = col

    rename = {v: k for k, v in col_map.items()}
    df = df.rename(columns=rename)

    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].str.strip().str.strip('"').str.strip()

    if "street_code" not in df.columns:
        logger.warning("No street_code column found")
        return pd.DataFrame()

    streets = df.drop_duplicates(subset=["street_code"]).copy()

    parts = []
    for c in ["street_class", "street_particle", "street_name"]:
        if c in streets.columns:
            parts.append(streets[c].fillna(""))

    if parts:
        streets["full_name"] = pd.concat(parts, axis=1).apply(
            lambda r: " ".join(s.strip() for s in r if s.strip()), axis=1
        )
    else:
        streets["full_name"] = streets.get("street_name", "Unknown")

    if "zone_code" in df.columns:
        zone_per_street = df.groupby("street_code")["zone_code"].agg(
            lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "0"
        )
        streets = streets.set_index("street_code")
        streets["zone_code"] = zone_per_street
        streets = streets.reset_index()

    logger.info(f"Extracted {len(streets)} unique streets")
    return streets


# ── Phase 7: (removed) ────────────────────────────────────────────
# Free zone generation removed - we don't have accurate data for
# free parking boundaries. The SER zones already show where parking
# is regulated, and everything outside is implicitly free/unregulated.


# ── Phase 8: Load into PostGIS ───────────────────────────────────

def load_to_postgis(
    zone_gdf: gpd.GeoDataFrame,
    meters_gdf: gpd.GeoDataFrame,
    spaces_gdf: gpd.GeoDataFrame,
    streets_df: pd.DataFrame,
):
    engine = get_engine()

    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))

    from app.database import Base
    from app.models import parking_meter, street, zone  # noqa: F401
    Base.metadata.create_all(engine)

    # Zones
    if len(zone_gdf) > 0:
        logger.info(f"Loading {len(zone_gdf)} zones...")
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE ser_zones RESTART IDENTITY CASCADE"))
        zone_gdf.to_postgis(
            "ser_zones", engine, if_exists="append", index=False,
            dtype={"geometry": Geometry("MULTIPOLYGON", srid=4326)},
        )

    # Parking meters
    if len(meters_gdf) > 0:
        logger.info(f"Loading {len(meters_gdf)} parking meters...")
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE parking_meters RESTART IDENTITY CASCADE"))
        meters_gdf.to_postgis(
            "parking_meters", engine, if_exists="append", index=False,
            dtype={"geometry": Geometry("POINT", srid=4326)},
        )

    # Parking spaces
    if len(spaces_gdf) > 0:
        logger.info(f"Loading {len(spaces_gdf)} parking spaces...")
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE parking_spaces RESTART IDENTITY CASCADE"))
        spaces_gdf.to_postgis(
            "parking_spaces", engine, if_exists="append", index=False,
            dtype={"geometry": Geometry("LINESTRING", srid=4326)},
        )

    # Streets
    if len(streets_df) > 0:
        logger.info(f"Loading {len(streets_df)} streets...")
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE streets RESTART IDENTITY CASCADE"))
        cols = ["street_code", "street_class", "street_particle", "street_name",
                "full_name", "zone_code"]
        available = [c for c in cols if c in streets_df.columns]
        streets_df[available].to_sql("streets", engine, if_exists="append", index=False)

    # Indexes
    logger.info("Creating indexes...")
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_ser_zones_geom ON ser_zones USING GIST (geometry)",
        "CREATE INDEX IF NOT EXISTS idx_parking_meters_geom ON parking_meters USING GIST (geometry)",
        "CREATE INDEX IF NOT EXISTS idx_parking_spaces_geom ON parking_spaces USING GIST (geometry)",
        "DROP INDEX IF EXISTS idx_streets_name_trgm",
        "CREATE INDEX idx_streets_name_trgm ON streets USING GIN (full_name gin_trgm_ops)",
    ]
    with engine.begin() as conn:
        for sql in indexes:
            try:
                conn.execute(text(sql))
            except Exception as e:
                logger.warning(f"Index warning: {e}")

    with engine.begin() as conn:
        for table in ["ser_zones", "parking_meters", "parking_spaces", "streets"]:
            conn.execute(text(f"ANALYZE {table}"))

    logger.info("Indexes created")


# ── Main pipeline ────────────────────────────────────────────────

async def run_pipeline():
    logger.info("=" * 60)
    logger.info("MuxedRoutes ETL Pipeline - Starting")
    logger.info("=" * 60)

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Phase 1: Download
    logger.info("PHASE 1: Downloading datasets...")
    from etl.download import download_all
    results = await download_all()
    for name, ok in results.items():
        logger.info(f"  {name}: {'OK' if ok else 'FAILED'}")

    # Phase 2: Load SER barrio polygons + ZBEDEP
    logger.info("PHASE 2: Loading zone polygons...")
    ser_polygons = load_zone_polygons()
    zbedep = create_zbedep_zone()
    # Mark all SER barrio polygons as generic "ser" (paid parking)
    ser_polygons["zone_type"] = "ser"
    zone_gdf = gpd.GeoDataFrame(
        pd.concat([ser_polygons, zbedep], ignore_index=True),
        crs="EPSG:4326",
    )
    logger.info(f"Zone polygons: {len(zone_gdf)} ({len(ser_polygons)} SER barrios + 1 ZBEDEP)")

    # Phase 3: Load parking objects (real SER data with colors)
    logger.info("PHASE 3: Loading parking objects with real colors...")
    meters_gdf, spaces_gdf = load_parking_objects(zone_gdf)

    # Log color distribution
    if len(spaces_gdf) > 0:
        for st, count in spaces_gdf["space_type"].value_counts().items():
            logger.info(f"  {st}: {count} spaces")

    # Phase 4: Load streets
    logger.info("PHASE 4: Loading streets...")
    streets_df = load_streets_from_ser()

    # Phase 5: Load into PostGIS
    logger.info("PHASE 5: Loading into PostGIS...")
    load_to_postgis(zone_gdf, meters_gdf, spaces_gdf, streets_df)

    # Summary
    logger.info("=" * 60)
    engine = get_engine()
    with engine.begin() as conn:
        for table in ["ser_zones", "parking_meters", "parking_spaces", "streets"]:
            try:
                count = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                logger.info(f"  {table}: {count} rows")
            except Exception:
                logger.info(f"  {table}: not found")
    logger.info("ETL Pipeline - Complete!")
    logger.info("=" * 60)


def main():
    asyncio.run(run_pipeline())


if __name__ == "__main__":
    main()
