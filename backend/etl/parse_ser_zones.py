"""Parse the official SER zone CSV (200077-1-zona-ser.csv).

This CSV maps street segments to SER zone codes but contains NO coordinates.
Schema (semicolon-separated, ISO-8859-1 encoding):
  COD_TIPO_VIA;DESC_TIPO_VIA;COD_VIA;DESC_VIA;COD_TRAMO;
  SECUENCIAL;TIPO_NUM;NUM_INICIO;NUM_FIN;DESC_BARRIO;ZONA_SER
"""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def parse_ser_csv(filepath: Path) -> pd.DataFrame:
    """Parse the SER zone CSV into a DataFrame."""
    logger.info(f"Parsing SER zone CSV: {filepath}")

    # Try different encodings and separators
    for encoding in ["utf-8", "iso-8859-1", "latin1", "cp1252"]:
        for sep in [";", ",", "\t"]:
            try:
                df = pd.read_csv(filepath, encoding=encoding, sep=sep, dtype=str)
                if len(df.columns) > 3:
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
        raise ValueError(f"Could not parse {filepath} with any encoding/separator")

    # Normalize column names
    df.columns = df.columns.str.strip().str.upper()

    # Map known column patterns
    col_map = {}
    for col in df.columns:
        col_lower = col.lower()
        if "cod_via" in col_lower and "tipo" not in col_lower:
            col_map["street_code"] = col
        elif "desc_via" in col_lower:
            col_map["street_name"] = col
        elif "tipo_num" in col_lower:
            col_map["range_type"] = col
        elif "num_inicio" in col_lower:
            col_map["range_start"] = col
        elif "num_fin" in col_lower:
            col_map["range_end"] = col
        elif "zona_ser" in col_lower:
            col_map["zone_code"] = col
        elif "desc_barrio" in col_lower or "barrio" in col_lower:
            col_map["neighborhood"] = col
        elif "desc_tipo_via" in col_lower:
            col_map["street_class"] = col

    logger.info(f"Column mapping: {col_map}")

    # Rename and select
    rename_map = {v: k for k, v in col_map.items()}
    df = df.rename(columns=rename_map)

    # Keep only mapped columns
    keep_cols = [c for c in col_map.keys() if c in df.columns]
    df = df[keep_cols].copy()

    # Clean zone codes
    if "zone_code" in df.columns:
        df["zone_code"] = df["zone_code"].str.strip()
        df = df[df["zone_code"].notna() & (df["zone_code"] != "")]
        logger.info(f"Unique zone codes: {df['zone_code'].nunique()}")

    logger.info(f"Parsed {len(df)} SER zone segments")
    return df
