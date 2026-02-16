"""Build zone polygons from portal points.

Groups portals by zone_code and creates polygon geometries
using convex hull or alpha shapes.
"""

import logging

import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiPoint, MultiPolygon, Polygon
from shapely.ops import unary_union

logger = logging.getLogger(__name__)

# Zone code -> zone type mapping
# Zone codes are typically numbers. Green zones are for residents only.
# The classification is approximate; ideally it comes from the Geoportal SHP data.
# If we don't have the SHP, we classify by common zone ranges.
GREEN_ZONE_DISTRICTS = {
    "ARGANZUELA", "RETIRO", "SALAMANCA", "CHAMBERI", "TETUAN",
    "CHAMBERÍ", "CHAMARTÍN", "CHAMARTIN", "MONCLOA-ARAVACA",
    "LATINA", "CARABANCHEL", "USERA", "PUENTE DE VALLECAS",
    "MORATALAZ", "CIUDAD LINEAL", "HORTALEZA", "VILLAVERDE",
    "VILLA DE VALLECAS", "VICÁLVARO", "SAN BLAS-CANILLEJAS",
    "BARAJAS",
}


def build_zone_polygons(
    portals_df: pd.DataFrame,
    buffer_meters: float = 50.0,
) -> gpd.GeoDataFrame:
    """
    Build zone polygons from grouped portal points.

    For each unique zone_code:
    1. Collect all portal points
    2. Create a buffered convex hull (or alpha shape for better precision)
    3. Classify as ser_verde or ser_azul
    """
    logger.info(f"Building zone polygons from {len(portals_df)} portals")

    # Filter to portals with zone assignments
    zoned = portals_df[portals_df["zone_code"] != "0"].copy()
    unzoned = portals_df[portals_df["zone_code"] == "0"].copy()

    # Build SER zone polygons
    zone_polys = []
    for zone_code, group in zoned.groupby("zone_code"):
        points = list(zip(group["lon"], group["lat"]))
        if len(points) < 3:
            # Not enough points for a polygon, create a buffer around points
            mp = MultiPoint(points)
            # Buffer in degrees (~50m at Madrid latitude)
            poly = mp.buffer(buffer_meters / 111000)
        else:
            mp = MultiPoint(points)
            hull = mp.convex_hull
            # Buffer slightly to include edge points
            poly = hull.buffer(buffer_meters / 111000)

        if poly.is_empty:
            continue

        # Ensure MultiPolygon
        if isinstance(poly, Polygon):
            poly = MultiPolygon([poly])
        elif not isinstance(poly, MultiPolygon):
            continue

        # Determine zone type
        neighborhood = group.get("neighborhood", pd.Series()).mode()
        neighborhood_name = neighborhood.iloc[0] if len(neighborhood) > 0 else ""

        zone_type = _classify_zone_type(zone_code, neighborhood_name)

        zone_polys.append({
            "zone_code": str(zone_code),
            "zone_name": f"Zona SER {zone_code}",
            "zone_type": zone_type,
            "district": group.get("district", pd.Series()).mode().iloc[0] if "district" in group.columns and len(group) > 0 else None,
            "neighborhood": neighborhood_name or None,
            "geometry": poly,
        })

    # Build free zone polygons (cluster nearby unzoned portals)
    if len(unzoned) > 0:
        free_polys = _build_free_zones(unzoned, buffer_meters)
        zone_polys.extend(free_polys)

    gdf = gpd.GeoDataFrame(zone_polys, crs="EPSG:4326")
    logger.info(f"Built {len(gdf)} zone polygons")
    return gdf


def _classify_zone_type(zone_code: str, neighborhood: str) -> str:
    """Classify a zone as ser_verde or ser_azul based on zone code patterns."""
    try:
        code_num = int(zone_code)
    except (ValueError, TypeError):
        return "ser_azul"

    # General pattern: lower zone numbers in central Madrid tend to be blue (general),
    # higher numbers in residential areas tend to be green (residents).
    # This is a rough heuristic; accurate classification requires the SHP color data.
    if code_num <= 50:
        return "ser_azul"
    else:
        return "ser_verde"


def _build_free_zones(
    unzoned_df: pd.DataFrame, buffer_meters: float
) -> list[dict]:
    """Build free-parking zone polygons from unzoned portals by clustering."""
    from shapely.geometry import Point

    logger.info(f"Building free zones from {len(unzoned_df)} unzoned portals")

    # Group by district for manageable clusters
    free_polys = []
    group_col = "district" if "district" in unzoned_df.columns else "postal_code"

    if group_col not in unzoned_df.columns:
        return free_polys

    for group_name, group in unzoned_df.groupby(group_col):
        if len(group) < 3:
            continue

        points = [Point(lon, lat) for lon, lat in zip(group["lon"], group["lat"])]
        mp = MultiPoint(points)
        hull = mp.convex_hull
        poly = hull.buffer(buffer_meters / 111000)

        if poly.is_empty:
            continue

        if isinstance(poly, Polygon):
            poly = MultiPolygon([poly])

        free_polys.append({
            "zone_code": f"FREE_{group_name}",
            "zone_name": f"Aparcamiento libre - {group_name}",
            "zone_type": "free",
            "district": str(group_name),
            "neighborhood": None,
            "geometry": poly,
        })

    logger.info(f"Built {len(free_polys)} free zone polygons")
    return free_polys
