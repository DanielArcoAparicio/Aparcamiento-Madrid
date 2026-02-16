import json
from typing import Any


def rows_to_feature_collection(
    rows: list[Any],
    geojson_attr: str = "geojson",
    properties_builder: callable = None,
) -> dict:
    """Convert a list of SQLAlchemy rows to a GeoJSON FeatureCollection."""
    features = []
    for row in rows:
        geojson_str = getattr(row, geojson_attr, None)
        if not geojson_str:
            continue

        geom = json.loads(geojson_str)
        props = properties_builder(row) if properties_builder else {}

        features.append({
            "type": "Feature",
            "geometry": geom,
            "properties": props,
        })

    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {"total_features": len(features)},
    }
