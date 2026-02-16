import { useState } from "react";
import { useMap, useMapEvents } from "react-leaflet";
import { ZONE_COLORS, ZONE_LABELS, OVERVIEW_ZONE_TYPES, DETAIL_ZONE_TYPES } from "@/utils/colors";

const DETAIL_ZOOM = 15;

export function Legend() {
  const map = useMap();
  const [zoom, setZoom] = useState(() => map.getZoom());

  useMapEvents({
    zoomend: () => setZoom(map.getZoom()),
  });

  const showDetail = zoom >= DETAIL_ZOOM;
  const types = showDetail ? DETAIL_ZONE_TYPES : OVERVIEW_ZONE_TYPES;

  return (
    <div
      className="absolute bottom-6 left-4 z-[1000] bg-white rounded-lg p-3 min-w-[160px]"
      style={{ boxShadow: "0 1px 4px rgba(0,0,0,0.3)" }}
    >
      <h4 className="text-xs font-medium mb-2 text-gray-500 uppercase tracking-wide">
        {showDetail ? "Tipo de Plaza" : "Zonas"}
      </h4>
      <div className="space-y-1.5">
        {types.map((type) => {
          const isPolygon = type === "zbedep" || type === "ser";
          return (
            <div key={type} className="flex items-center gap-2">
              {isPolygon ? (
                <span
                  className="w-3.5 h-3.5 rounded-[3px] border"
                  style={{
                    backgroundColor: ZONE_COLORS[type] + "33",
                    borderColor: ZONE_COLORS[type],
                  }}
                />
              ) : (
                <span
                  className="w-3.5 h-[3px] rounded-full"
                  style={{ backgroundColor: ZONE_COLORS[type] }}
                />
              )}
              <span className="text-[11px] text-gray-700">{ZONE_LABELS[type]}</span>
            </div>
          );
        })}
      </div>
      <p className="text-[9px] text-gray-400 mt-2 leading-tight">
        {showDetail ? "Alejar para vista general" : "Acercar para detalle verde/azul"}
      </p>
    </div>
  );
}
