import { create } from "zustand";
import type { ZoneProperties } from "@/types/zone";

interface MapState {
  center: [number, number];
  zoom: number;
  selectedZone: ZoneProperties | null;
  setCenter: (center: [number, number]) => void;
  setZoom: (zoom: number) => void;
  selectZone: (zone: ZoneProperties | null) => void;
}

export const useMapStore = create<MapState>((set) => ({
  center: [40.4168, -3.7038],
  zoom: 13,
  selectedZone: null,
  setCenter: (center) => set({ center }),
  setZoom: (zoom) => set({ zoom }),
  selectZone: (zone) => set({ selectedZone: zone }),
}));
