import { apiFetch } from "./api";
import type { RouteResponse, MixedRouteResponse } from "@/types/route";

interface RouteParams {
  origin_lat: number;
  origin_lon: number;
  dest_lat: number;
  dest_lon: number;
}

export const routeApi = {
  getCarRoute(params: RouteParams): Promise<RouteResponse> {
    return apiFetch("/route/car", params);
  },

  getTransitRoute(params: RouteParams): Promise<RouteResponse> {
    return apiFetch("/route/transit", params);
  },

  getMixedRoute(
    params: RouteParams & { max_walk_km?: number }
  ): Promise<MixedRouteResponse> {
    return apiFetch("/route/mixed", params);
  },
};
