#!/bin/bash
# Build OTP graph from GTFS feeds + OSM data
set -e

OTP_DIR="./data/otp"

# Verify data files exist
echo "=== Checking data files ==="
for f in "$OTP_DIR"/*.gtfs.zip; do
  if [ ! -f "$f" ]; then
    echo "ERROR: No GTFS files found. Run download-gtfs.sh first."
    exit 1
  fi
  echo "  Found: $(basename "$f") ($(du -h "$f" | cut -f1))"
done

if [ ! -f "$OTP_DIR/madrid-latest.osm.pbf" ]; then
  echo "ERROR: OSM file not found. Run download-gtfs.sh first."
  exit 1
fi
echo "  Found: madrid-latest.osm.pbf ($(du -h "$OTP_DIR/madrid-latest.osm.pbf" | cut -f1))"

echo ""
echo "=== Building OTP graph (this may take several minutes) ==="
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "$(pwd)/$OTP_DIR:/var/opentripplanner" \
  -e JAVA_TOOL_OPTIONS='-Xmx6g' \
  opentripplanner/opentripplanner:latest \
  --build --save

echo ""
echo "=== OTP graph built successfully ==="
ls -lh "$OTP_DIR"/*.obj 2>/dev/null || ls -lh "$OTP_DIR"/graph* 2>/dev/null || echo "(graph files created)"
echo ""
echo "Start OTP with:"
echo "  docker compose -f docker-compose.yml -f docker-compose.osrm.yml -f docker-compose.otp.yml up"
