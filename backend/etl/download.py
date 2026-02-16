"""Download Madrid parking zone data from official + community sources."""

import io
import json
import logging
import zipfile
from pathlib import Path

import geopandas as gpd
import httpx
from shapely.geometry import mapping

logger = logging.getLogger(__name__)

RAW_DIR = Path("/app/data/raw")

DATASETS = {
    "ser_zones_csv": {
        "url": "https://datos.madrid.es/egob/catalogo/200077-1-zona-ser.csv",
        "filename": "zona-ser.csv",
    },
    "zonas_geojson": {
        "url": "https://raw.githubusercontent.com/jjimenezshaw/Zona-SER-Madrid/master/web/zonas.geojson",
        "filename": "zonas-ser.geojson",
    },
    "objects_geojson": {
        "url": "https://raw.githubusercontent.com/jjimenezshaw/Zona-SER-Madrid/master/web/objects.geojson",
        "filename": "objects-ser.geojson",
    },
    "plazas_csv": {
        "url": "https://raw.githubusercontent.com/jjimenezshaw/Zona-SER-Madrid/master/sources/Listado_plazas_SER_2023_08.csv",
        "filename": "plazas-ser.csv",
    },
    "parquimetros_csv": {
        "url": "https://raw.githubusercontent.com/jjimenezshaw/Zona-SER-Madrid/master/sources/Parquimetros_2023_08.csv",
        "filename": "parquimetros.csv",
    },
}

ZBEDEP_ZIP_URL = "https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/MOVILIDAD/ZBEDEP/ZBEDEP_Distrito_Centro.zip"


async def download_file(url: str, dest: Path) -> bool:
    """Download a file from URL to destination path."""
    logger.info(f"Downloading {url} -> {dest}")
    try:
        async with httpx.AsyncClient(
            timeout=120.0, follow_redirects=True
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(response.content)
            logger.info(f"Downloaded {dest.name} ({len(response.content)} bytes)")
            return True
    except Exception as e:
        logger.error(f"Failed to download {url}: {e}")
        return False


async def download_zbedep() -> bool:
    """Download official ZBEDEP boundary from Madrid Geoportal and convert to GeoJSON."""
    dest = RAW_DIR / "zbedep_real.geojson"
    if dest.exists() and dest.stat().st_size > 0:
        logger.info(f"Skipping ZBEDEP: {dest.name} already exists")
        return True

    logger.info(f"Downloading ZBEDEP boundary from {ZBEDEP_ZIP_URL}")
    try:
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            r = await client.get(ZBEDEP_ZIP_URL)
            r.raise_for_status()

        z = zipfile.ZipFile(io.BytesIO(r.content))
        shp_files = [f for f in z.namelist() if f.endswith("Limite.shp")]
        if not shp_files:
            logger.error("No Limite.shp found in ZBEDEP zip")
            return False

        import tempfile, os
        tmpdir = tempfile.mkdtemp()
        z.extractall(tmpdir)
        gdf = gpd.read_file(os.path.join(tmpdir, shp_files[0]))

        if gdf.crs and gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)

        geom = gdf.iloc[0].geometry
        geojson_data = {
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "geometry": mapping(geom),
                "properties": {"name": "ZBEDEP Distrito Centro"},
            }],
        }
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(geojson_data, f)

        logger.info(f"ZBEDEP boundary saved ({len(geom.exterior.coords)} vertices)")
        return True
    except Exception as e:
        logger.error(f"Failed to download ZBEDEP: {e}")
        return False


async def download_all() -> dict[str, bool]:
    """Download all configured datasets."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, info in DATASETS.items():
        dest = RAW_DIR / info["filename"]
        if dest.exists() and dest.stat().st_size > 0:
            logger.info(f"Skipping {name}: {dest.name} already exists")
            results[name] = True
            continue
        results[name] = await download_file(info["url"], dest)

    results["zbedep_boundary"] = await download_zbedep()
    return results
