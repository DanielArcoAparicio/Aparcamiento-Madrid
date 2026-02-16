import type { ZoneType } from "@/types/zone";

export const ZONE_COLORS: Record<ZoneType, string> = {
  ser: "#f59e0b",
  ser_verde: "#22c55e",
  ser_azul: "#3b82f6",
  ser_naranja: "#f97316",
  ser_alta_rotacion: "#a855f7",
  ser_rojo: "#ef4444",
  zbedep: "#ef4444",
};

export const ZONE_LABELS: Record<ZoneType, string> = {
  ser: "Zona de Pago (SER)",
  ser_verde: "SER Verde (Residentes)",
  ser_azul: "SER Azul (General)",
  ser_naranja: "SER Naranja",
  ser_alta_rotacion: "Alta Rotacion",
  ser_rojo: "SER Rojo",
  zbedep: "Madrid 360 (ZBEDEP)",
};

// All filterable types
export const ALL_ZONE_TYPES: ZoneType[] = [
  "ser_verde",
  "ser_azul",
  "zbedep",
];

// Types shown in legend at low zoom
export const OVERVIEW_ZONE_TYPES: ZoneType[] = [
  "ser",
  "zbedep",
];

// Types shown in legend at high zoom
export const DETAIL_ZONE_TYPES: ZoneType[] = [
  "ser_verde",
  "ser_azul",
  "zbedep",
];
