"""Parse Madrid Central / ZBEDEP boundary data."""

import json
import logging
from pathlib import Path

import geopandas as gpd
from shapely.geometry import MultiPolygon, Polygon, shape

logger = logging.getLogger(__name__)


def parse_zbedep(filepath: Path) -> gpd.GeoDataFrame:
    """Parse ZBEDEP (Madrid Central) zone boundary.

    Can handle GeoJSON, KML, or CSV formats.
    """
    logger.info(f"Parsing ZBEDEP data: {filepath}")

    suffix = filepath.suffix.lower()

    if suffix in (".geojson", ".json"):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        features = data.get("features", [data] if "geometry" in data else [])
        polys = []
        for feat in features:
            geom = shape(feat.get("geometry", feat))
            if isinstance(geom, Polygon):
                geom = MultiPolygon([geom])
            polys.append(geom)

        if polys:
            geometry = polys[0]
        else:
            raise ValueError("No polygon found in ZBEDEP GeoJSON")

    elif suffix == ".shp":
        gdf = gpd.read_file(filepath)
        geometry = gdf.geometry.iloc[0]
        if isinstance(geometry, Polygon):
            geometry = MultiPolygon([geometry])

    else:
        raise ValueError(f"Unsupported ZBEDEP format: {suffix}")

    result = gpd.GeoDataFrame(
        [
            {
                "zone_code": "ZBEDEP_MC",
                "zone_name": "Madrid Central (ZBEDEP)",
                "zone_type": "zbedep",
                "district": "Centro",
                "neighborhood": None,
                "geometry": geometry,
            }
        ],
        crs="EPSG:4326",
    )
    logger.info("Parsed ZBEDEP zone boundary")
    return result


def create_default_zbedep() -> gpd.GeoDataFrame:
    """Create a default approximate Madrid Central boundary polygon.

    This is used when no official GeoJSON is available.
    The polygon approximates the Madrid Central / ZBEDEP low-emissions zone
    which covers most of the Centro district.
    """
    # Approximate Madrid Central boundary (Centro district perimeter)
    madrid_central_coords = [
        (-3.7136, 40.4280),  # NW - Plaza de España area
        (-3.7050, 40.4310),  # N - Malasaña
        (-3.6980, 40.4300),  # NE - Alonso Martínez
        (-3.6920, 40.4260),  # E - Colón
        (-3.6880, 40.4200),  # SE - Cibeles
        (-3.6900, 40.4130),  # S - Atocha
        (-3.6950, 40.4100),  # SW - Embajadores
        (-3.7050, 40.4100),  # W - Puerta de Toledo
        (-3.7130, 40.4150),  # W - Palacio Real
        (-3.7160, 40.4220),  # NW - Templo de Debod
        (-3.7136, 40.4280),  # close polygon
    ]

    poly = Polygon(madrid_central_coords)
    geometry = MultiPolygon([poly])

    return gpd.GeoDataFrame(
        [
            {
                "zone_code": "ZBEDEP_MC",
                "zone_name": "Madrid Central (ZBEDEP)",
                "zone_type": "zbedep",
                "district": "Centro",
                "neighborhood": None,
                "geometry": geometry,
            }
        ],
        crs="EPSG:4326",
    )
