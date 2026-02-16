import { apiFetch } from "./api";
import type { GeoJSONFeatureCollection } from "@/types/geojson";
import type { FeatureProperties, ZoneAtPointResponse } from "@/types/zone";

export const zoneApi = {
  getZonePolygons(): Promise<GeoJSONFeatureCollection<FeatureProperties>> {
    return apiFetch("/zones/polygons");
  },

  getAllZones(params?: {
    types?: string;
    bbox?: string;
  }): Promise<GeoJSONFeatureCollection<FeatureProperties>> {
    return apiFetch("/zones/all", params);
  },

  getSerZones(params?: {
    zone_type?: string;
    bbox?: string;
    simplify?: number;
  }): Promise<GeoJSONFeatureCollection<FeatureProperties>> {
    return apiFetch("/zones/ser", params);
  },

  getFreeZones(params?: {
    bbox?: string;
  }): Promise<GeoJSONFeatureCollection<FeatureProperties>> {
    return apiFetch("/zones/free", params);
  },

  getZbedepZones(): Promise<GeoJSONFeatureCollection<FeatureProperties>> {
    return apiFetch("/zones/zbedep");
  },

  getZoneAtPoint(
    lat: number,
    lon: number
  ): Promise<ZoneAtPointResponse> {
    return apiFetch("/zones/at-point", { lat, lon });
  },
};
