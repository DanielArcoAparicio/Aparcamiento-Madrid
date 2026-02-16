export interface RouteLeg {
  duration_seconds: number;
  distance_meters: number;
  geometry: {
    type: string;
    coordinates: number[][];
  };
  instructions?: Array<{
    type: string;
    instruction: string;
    distance: number;
    duration: number;
  }>;
}

export interface ParkingPoint {
  lat: number;
  lon: number;
  label: string;
  distance_to_dest_m?: number;
}

export interface MixedRouteResult {
  rank: number;
  total_duration_seconds: number;
  total_distance_meters: number;
  car_leg: RouteLeg;
  parking_point: ParkingPoint;
  walk_leg: RouteLeg | null;
}

export interface RouteResponse {
  routes: RouteLeg[];
}

export interface MixedRouteResponse {
  type: "direct" | "mixed" | "direct_fallback" | "error";
  routes: MixedRouteResult[];
  message?: string;
}
