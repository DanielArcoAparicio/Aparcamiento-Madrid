"""Parse the official Madrid callejero (street directory) with coordinates.

The callejero CSV contains address points (portals) with UTM ETRS89 coordinates.
These need to be converted to WGS84 (EPSG:4326) for use with Leaflet/GeoJSON.
"""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def parse_callejero(filepath: Path) -> pd.DataFrame:
    """Parse the callejero CSV into a DataFrame with WGS84 coordinates."""
    logger.info(f"Parsing callejero: {filepath}")

    for encoding in ["utf-8", "iso-8859-1", "latin1", "cp1252"]:
        for sep in [";", ",", "\t"]:
            try:
                df = pd.read_csv(filepath, encoding=encoding, sep=sep, dtype=str)
                if len(df.columns) > 5:
                    logger.info(
                        f"Parsed with encoding={encoding}, sep='{sep}': "
                        f"{len(df)} rows, {len(df.columns)} columns"
                    )
                    logger.info(f"Columns: {list(df.columns)}")
                    break
            except Exception:
                continue
        else:
            continue
        break
    else:
        raise ValueError(f"Could not parse {filepath}")

    df.columns = df.columns.str.strip().str.upper()

    # Identify coordinate columns (could be UTM or WGS84)
    col_map = {}
    for col in df.columns:
        col_lower = col.lower()
        if "cod_via" in col_lower and "tipo" not in col_lower:
            col_map["street_code"] = col
        elif "nom_via" in col_lower or "desc_via" in col_lower:
            col_map["street_name"] = col
        elif col_lower in ("numero", "num", "num_portal"):
            col_map["number"] = col
        elif "calificador" in col_lower or "qualifier" in col_lower:
            col_map["qualifier"] = col
        elif "cod_postal" in col_lower or "postal" in col_lower:
            col_map["postal_code"] = col
        elif "distrito" in col_lower or "cod_dist" in col_lower:
            col_map["district"] = col
        elif "barrio" in col_lower:
            col_map["neighborhood"] = col
        elif "coordenada_x" in col_lower or col_lower == "coord_x" or col_lower == "utm_x":
            col_map["utm_x"] = col
        elif "coordenada_y" in col_lower or col_lower == "coord_y" or col_lower == "utm_y":
            col_map["utm_y"] = col
        elif "latitud" in col_lower or col_lower == "lat":
            col_map["lat"] = col
        elif "longitud" in col_lower or col_lower == "lon" or col_lower == "lng":
            col_map["lon"] = col
        elif "clase_via" in col_lower or "tipo_via" in col_lower:
            col_map["street_class"] = col

    logger.info(f"Callejero column mapping: {col_map}")

    rename_map = {v: k for k, v in col_map.items()}
    df = df.rename(columns=rename_map)

    # Convert coordinate columns to float
    has_wgs84 = "lat" in df.columns and "lon" in df.columns
    has_utm = "utm_x" in df.columns and "utm_y" in df.columns

    if has_wgs84:
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        df = df.dropna(subset=["lat", "lon"])
        logger.info("Using WGS84 coordinates directly")
    elif has_utm:
        from app.spatial.projections import utm_to_wgs84

        df["utm_x"] = pd.to_numeric(df["utm_x"], errors="coerce")
        df["utm_y"] = pd.to_numeric(df["utm_y"], errors="coerce")
        df = df.dropna(subset=["utm_x", "utm_y"])

        # Convert UTM to WGS84
        coords = df.apply(
            lambda row: utm_to_wgs84(row["utm_x"], row["utm_y"]), axis=1
        )
        df["lat"] = coords.apply(lambda c: c[0])
        df["lon"] = coords.apply(lambda c: c[1])
        logger.info("Converted UTM ETRS89 -> WGS84")
    else:
        raise ValueError("No coordinate columns found in callejero")

    # Filter to valid Madrid coordinates
    madrid_mask = (
        (df["lat"] > 40.30) & (df["lat"] < 40.55)
        & (df["lon"] > -3.85) & (df["lon"] < -3.55)
    )
    before = len(df)
    df = df[madrid_mask]
    logger.info(f"Filtered to Madrid bounds: {before} -> {len(df)} rows")

    if "number" in df.columns:
        df["number"] = pd.to_numeric(df["number"], errors="coerce")

    logger.info(f"Parsed {len(df)} callejero portals")
    return df
