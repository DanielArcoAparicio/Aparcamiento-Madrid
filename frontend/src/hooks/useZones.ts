import { useQuery } from "@tanstack/react-query";
import { zoneApi } from "@/services/zoneApi";

/** Barrio-level polygons for low-zoom overview (lightweight, no bbox needed) */
export function useZonePolygons() {
  return useQuery({
    queryKey: ["zones", "polygons"],
    queryFn: () => zoneApi.getZonePolygons(),
    staleTime: 60 * 60 * 1000,
    gcTime: 60 * 60 * 1000,
    refetchOnWindowFocus: false,
  });
}

/** Individual parking spaces for high-zoom detail (bbox-filtered) */
export function useZones(bbox?: string) {
  return useQuery({
    queryKey: ["zones", "all", bbox],
    queryFn: () => zoneApi.getAllZones({ bbox }),
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: !!bbox,
  });
}
