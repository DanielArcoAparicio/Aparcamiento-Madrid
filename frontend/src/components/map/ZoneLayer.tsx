import { useCallback, useEffect, useRef, useState } from "react";
import { useMap, useMapEvents } from "react-leaflet";
import L from "leaflet";
import { useZones, useZonePolygons } from "@/hooks/useZones";
import { useFilterStore } from "@/stores/filterStore";
import { ZONE_COLORS, ZONE_LABELS } from "@/utils/colors";
import type { FeatureProperties, ZoneType } from "@/types/zone";

/** Zoom threshold: below this show polygons, at/above show parking spaces */
const DETAIL_ZOOM = 15;

function getFeatureType(props: FeatureProperties): ZoneType {
  if ("space_type" in props) return props.space_type;
  if ("zone_type" in props) return props.zone_type;
  return "ser_verde";
}

function getBboxString(map: L.Map): string {
  const b = map.getBounds();
  return `${b.getWest()},${b.getSouth()},${b.getEast()},${b.getNorth()}`;
}

export function ZoneLayer() {
  const map = useMap();
  const activeFilters = useFilterStore((s) => s.activeFilters);

  const polygonLayerRef = useRef<L.GeoJSON | null>(null);
  const spacesLayerRef = useRef<L.GeoJSON | null>(null);
  const canvasRef = useRef<L.Canvas | null>(null);

  const [zoom, setZoom] = useState(() => map.getZoom());
  const [bbox, setBbox] = useState<string>(() => getBboxString(map));

  const update = useCallback(() => {
    setZoom(map.getZoom());
    setBbox(getBboxString(map));
  }, [map]);

  useMapEvents({
    moveend: update,
    zoomend: update,
  });

  const showDetail = zoom >= DETAIL_ZOOM;

  // Always fetch polygons (lightweight, ~60 features)
  const { data: polygons } = useZonePolygons();

  // Only fetch parking spaces when zoomed in
  const { data: spaces, isLoading: spacesLoading } = useZones(
    showDetail ? bbox : undefined
  );

  // ─── Low-zoom: polygon layer (SER barrios + ZBEDEP) ───
  useEffect(() => {
    if (!map) return;

    if (polygonLayerRef.current) {
      map.removeLayer(polygonLayerRef.current);
      polygonLayerRef.current = null;
    }

    // Only show polygons when NOT in detail mode
    if (showDetail) return;
    if (!polygons || polygons.features.length === 0) return;

    const filtered = {
      ...polygons,
      features: polygons.features.filter((f) => {
        const ft = getFeatureType(f.properties as FeatureProperties);
        // "ser" polygon visible if either verde or azul filter is active
        if (ft === "ser") {
          return activeFilters.has("ser_verde") || activeFilters.has("ser_azul");
        }
        return activeFilters.has(ft);
      }),
    };

    if (filtered.features.length === 0) return;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const layer = L.geoJSON(filtered as any, {
      style: (feature) => {
        const props = feature?.properties as FeatureProperties | undefined;
        const ft = props ? getFeatureType(props) : "ser";
        const color = props?.color || ZONE_COLORS[ft] || "#6b7280";
        return {
          fillColor: color,
          fillOpacity: 0.2,
          color: color,
          weight: 2,
          opacity: 0.6,
        };
      },
      onEachFeature: (feature, featureLayer) => {
        const props = feature.properties as FeatureProperties;
        const ft = getFeatureType(props);
        const label = ZONE_LABELS[ft] || ft;
        const color = props.color || ZONE_COLORS[ft] || "#6b7280";
        const name = (props as any).zone_name || (props as any).zone_code;
        featureLayer.bindPopup(`
          <div>
            <h3 style="margin:0 0 4px">${name}</h3>
            <span style="background:${color};color:white;padding:2px 8px;border-radius:4px;font-size:12px">${label}</span>
            ${(props as any).district ? `<p style="margin:4px 0"><strong>Distrito:</strong> ${(props as any).district}</p>` : ""}
            ${(props as any).neighborhood ? `<p style="margin:4px 0"><strong>Barrio:</strong> ${(props as any).neighborhood}</p>` : ""}
          </div>
        `);
      },
    });

    layer.addTo(map);
    polygonLayerRef.current = layer;

    return () => {
      if (polygonLayerRef.current) {
        map.removeLayer(polygonLayerRef.current);
        polygonLayerRef.current = null;
      }
    };
  }, [map, polygons, activeFilters, showDetail]);

  // ─── High-zoom: parking spaces layer (LineStrings verde/azul) ───
  useEffect(() => {
    if (!map) return;

    if (spacesLayerRef.current) {
      map.removeLayer(spacesLayerRef.current);
      spacesLayerRef.current = null;
    }

    if (!showDetail) return;
    if (spacesLoading || !spaces || spaces.features.length === 0) return;

    if (!canvasRef.current) {
      canvasRef.current = L.canvas({ padding: 0.5 });
    }

    const filtered = {
      ...spaces,
      features: spaces.features.filter((f) => {
        const ft = getFeatureType(f.properties as FeatureProperties);
        return activeFilters.has(ft);
      }),
    };

    if (filtered.features.length === 0) return;

    const geoJsonOptions: L.GeoJSONOptions = {
      style: (feature) => {
        const props = feature?.properties as FeatureProperties | undefined;
        const ft = props ? getFeatureType(props) : "ser_verde";
        const color = props?.color || ZONE_COLORS[ft] || "#6b7280";
        const isLine = feature?.geometry?.type === "LineString";

        if (isLine) {
          return {
            color: color,
            weight: 4,
            opacity: 0.85,
            interactive: false,
          };
        }
        // Polygon (ZBEDEP)
        return {
          fillColor: color,
          fillOpacity: 0.15,
          color: color,
          weight: 2,
          opacity: 0.6,
        };
      },
      onEachFeature: (feature, featureLayer) => {
        if (feature.geometry.type !== "LineString") {
          const props = feature.properties as FeatureProperties;
          const ft = getFeatureType(props);
          const label = ZONE_LABELS[ft] || ft;
          const color = props.color || ZONE_COLORS[ft] || "#6b7280";
          featureLayer.bindPopup(`
            <div>
              <h3 style="margin:0 0 4px">${(props as any).zone_name || props.zone_code}</h3>
              <span style="background:${color};color:white;padding:2px 8px;border-radius:4px;font-size:12px">${label}</span>
              ${(props as any).district ? `<p style="margin:4px 0"><strong>Distrito:</strong> ${(props as any).district}</p>` : ""}
            </div>
          `);
        }
      },
    };

    // Canvas renderer for performance
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    (geoJsonOptions as any).renderer = canvasRef.current;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const layer = L.geoJSON(filtered as any, geoJsonOptions);
    layer.addTo(map);
    spacesLayerRef.current = layer;

    return () => {
      if (spacesLayerRef.current) {
        map.removeLayer(spacesLayerRef.current);
        spacesLayerRef.current = null;
      }
    };
  }, [map, spaces, spacesLoading, activeFilters, showDetail]);

  return null;
}
