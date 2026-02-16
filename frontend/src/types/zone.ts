export type ZoneType =
  | "ser"
  | "ser_verde"
  | "ser_azul"
  | "ser_naranja"
  | "ser_alta_rotacion"
  | "ser_rojo"
  | "zbedep";

// Properties for parking spaces (LineString features)
export interface SpaceProperties {
  zone_code: string;
  space_type: ZoneType;
  street_name: string | null;
  num_plazas: number;
  color: string;
}

// Properties for zone polygons (ZBEDEP)
export interface ZoneProperties {
  zone_code: string;
  zone_name: string | null;
  zone_type: ZoneType;
  district: string | null;
  neighborhood: string | null;
  color: string;
}

// Union type for features in the combined response
export type FeatureProperties = SpaceProperties | ZoneProperties;

export interface ZoneAtPointResponse {
  found: boolean;
  zone_code?: string;
  zone_name?: string;
  zone_type?: ZoneType;
  color?: string;
  distance_m?: number;
}
