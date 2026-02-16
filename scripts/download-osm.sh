#!/bin/bash
# Download Madrid community OSM extract for OSRM routing
set -e

DATA_DIR="./data/osrm"
mkdir -p "$DATA_DIR"

echo "Downloading Madrid community OSM extract from Geofabrik..."
wget -O "$DATA_DIR/madrid-latest.osm.pbf" \
  "https://download.geofabrik.de/europe/spain/madrid-latest.osm.pbf"

echo "Download complete: $DATA_DIR/madrid-latest.osm.pbf"
ls -lh "$DATA_DIR/madrid-latest.osm.pbf"
