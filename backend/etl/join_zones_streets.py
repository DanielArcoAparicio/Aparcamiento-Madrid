"""Join SER zone data with callejero portal coordinates.

The SER CSV has no coordinates but has street_code + address ranges + zone_code.
The callejero has street_code + number + coordinates.
We join them to assign a zone_code to each portal point.
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def join_zones_with_portals(
    ser_df: pd.DataFrame, callejero_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Join SER zone assignments with callejero portal coordinates.

    For each portal, find the SER segment that matches:
    - Same street_code
    - Portal number falls within [range_start, range_end]
    - Correct parity (odd/even) if range_type indicates
    """
    logger.info(
        f"Joining {len(ser_df)} SER segments with {len(callejero_df)} portals"
    )

    # Ensure street_code is string and stripped
    ser_df = ser_df.copy()
    callejero_df = callejero_df.copy()

    for df in [ser_df, callejero_df]:
        if "street_code" in df.columns:
            df["street_code"] = df["street_code"].astype(str).str.strip()

    # Convert range numbers
    if "range_start" in ser_df.columns:
        ser_df["range_start"] = pd.to_numeric(ser_df["range_start"], errors="coerce").fillna(0).astype(int)
    if "range_end" in ser_df.columns:
        ser_df["range_end"] = pd.to_numeric(ser_df["range_end"], errors="coerce").fillna(99999).astype(int)

    # Join on street_code
    merged = callejero_df.merge(
        ser_df[["street_code", "range_type", "range_start", "range_end", "zone_code"]].drop_duplicates(),
        on="street_code",
        how="left",
        suffixes=("", "_ser"),
    )

    logger.info(f"After street_code join: {len(merged)} rows")

    # Filter by number range
    if "number" in merged.columns and "range_start" in merged.columns:
        number = merged["number"].fillna(0).astype(int)
        in_range = (number >= merged["range_start"]) & (number <= merged["range_end"])

        # Check parity if range_type is specified
        if "range_type" in merged.columns:
            is_odd = merged["range_type"].str.lower().str.contains("impar", na=False)
            is_even = merged["range_type"].str.lower().str.contains("par", na=False)
            parity_ok = (
                (~is_odd & ~is_even)  # no parity constraint
                | (is_odd & (number % 2 == 1))
                | (is_even & (number % 2 == 0))
            )
            in_range = in_range & parity_ok

        # Keep matching rows or rows without SER data (zone_code is NaN)
        has_zone = merged["zone_code"].notna()
        merged = merged[~has_zone | in_range]

    # Deduplicate: keep the row with the most specific match
    merged = merged.drop_duplicates(
        subset=["street_code", "number", "lat", "lon"], keep="first"
    )

    # Portals without zone = free/unregulated
    merged["zone_code"] = merged["zone_code"].fillna("0")

    zone_assigned = merged["zone_code"] != "0"
    logger.info(
        f"Result: {len(merged)} portals, "
        f"{zone_assigned.sum()} with SER zone, "
        f"{(~zone_assigned).sum()} free/unregulated"
    )

    return merged
