from pyproj import Transformer

# UTM ETRS89 Zone 30 (EPSG:25830) -> WGS84 (EPSG:4326)
_transformer = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)


def utm_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convert UTM ETRS89 Zone 30 coordinates to WGS84 lat/lon."""
    lon, lat = _transformer.transform(x, y)
    return lat, lon


def utm_to_wgs84_xy(x: float, y: float) -> tuple[float, float]:
    """Convert UTM ETRS89 Zone 30 coordinates to WGS84 (lon, lat) for GeoJSON."""
    lon, lat = _transformer.transform(x, y)
    return lon, lat
