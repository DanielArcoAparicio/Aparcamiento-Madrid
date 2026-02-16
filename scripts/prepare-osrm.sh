#!/bin/bash
# Preprocess Madrid OSM data for OSRM (car + foot profiles)
set -e

DATA_DIR="./data/osrm"
PBF_FILE="$DATA_DIR/madrid-latest.osm.pbf"

if [ ! -f "$PBF_FILE" ]; then
  echo "ERROR: OSM file not found. Run download-osm.sh first."
  exit 1
fi

# --- CAR profile ---
echo "=== Processing CAR profile ==="
mkdir -p "$DATA_DIR/car"
cp "$PBF_FILE" "$DATA_DIR/car/madrid-latest.osm.pbf"

echo "[car] Step 1/3: Extracting..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/car:/data" osrm/osrm-backend:latest \
  osrm-extract -p /opt/car.lua /data/madrid-latest.osm.pbf

echo "[car] Step 2/3: Partitioning..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/car:/data" osrm/osrm-backend:latest \
  osrm-partition /data/madrid-latest.osrm

echo "[car] Step 3/3: Customizing..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/car:/data" osrm/osrm-backend:latest \
  osrm-customize /data/madrid-latest.osrm

echo "Car profile ready!"

# --- FOOT profile ---
echo "=== Processing FOOT profile ==="
mkdir -p "$DATA_DIR/foot"
cp "$PBF_FILE" "$DATA_DIR/foot/madrid-latest.osm.pbf"

echo "[foot] Step 1/3: Extracting..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/foot:/data" osrm/osrm-backend:latest \
  osrm-extract -p /opt/foot.lua /data/madrid-latest.osm.pbf

echo "[foot] Step 2/3: Partitioning..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/foot:/data" osrm/osrm-backend:latest \
  osrm-partition /data/madrid-latest.osrm

echo "[foot] Step 3/3: Customizing..."
docker run --rm -t -v "$(pwd)/$DATA_DIR/foot:/data" osrm/osrm-backend:latest \
  osrm-customize /data/madrid-latest.osrm

echo "Foot profile ready!"

echo ""
echo "All OSRM profiles ready!"
echo "Start with: docker compose -f docker-compose.yml -f docker-compose.osrm.yml up"
