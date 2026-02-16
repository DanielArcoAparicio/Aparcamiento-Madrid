#!/bin/bash
# Download Madrid GTFS feeds from CRTM for OpenTripPlanner
set -e

OTP_DIR="./data/otp"
mkdir -p "$OTP_DIR"

echo "=== Downloading Madrid GTFS feeds ==="

# Metro de Madrid
echo "[1/3] Downloading Metro GTFS..."
curl -L -o "$OTP_DIR/madrid-metro.gtfs.zip" \
  "https://crtm.maps.arcgis.com/sharing/rest/content/items/5c7f2951962540d69ffe8f640d94c246/data"

# EMT Bus
echo "[2/3] Downloading EMT Bus GTFS..."
curl -L -o "$OTP_DIR/madrid-emt.gtfs.zip" \
  "https://crtm.maps.arcgis.com/sharing/rest/content/items/868df0e58fca47e79b942902dffd7da0/data"

# Cercanias
echo "[3/3] Downloading Cercanias GTFS..."
curl -L -o "$OTP_DIR/madrid-cercanias.gtfs.zip" \
  "https://crtm.maps.arcgis.com/sharing/rest/content/items/1a25440bf66f499bae2657ec7fb40144/data"

# Copy OSM PBF (reuse from OSRM download)
OSM_FILE="./data/osrm/madrid-latest.osm.pbf"
if [ -f "$OSM_FILE" ]; then
  echo "Copying OSM data from OSRM directory..."
  cp "$OSM_FILE" "$OTP_DIR/madrid-latest.osm.pbf"
else
  echo "OSM file not found at $OSM_FILE"
  echo "Downloading Madrid OSM extract..."
  curl -L -o "$OTP_DIR/madrid-latest.osm.pbf" \
    "https://download.geofabrik.de/europe/spain/madrid-latest.osm.pbf"
fi

echo ""
echo "=== GTFS downloads complete ==="
ls -lh "$OTP_DIR"/*.zip "$OTP_DIR"/*.pbf 2>/dev/null
echo ""
echo "Next step: bash scripts/build-otp-graph.sh"
