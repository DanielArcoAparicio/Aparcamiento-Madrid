import { create } from "zustand";
import type { ZoneType } from "@/types/zone";
import { ALL_ZONE_TYPES } from "@/utils/colors";

interface FilterState {
  activeFilters: Set<ZoneType>;
  showParkingMeters: boolean;
  toggleFilter: (type: ZoneType) => void;
  setAllFilters: (active: boolean) => void;
  toggleParkingMeters: () => void;
}

export const useFilterStore = create<FilterState>((set) => ({
  activeFilters: new Set<ZoneType>(ALL_ZONE_TYPES),
  showParkingMeters: false,
  toggleFilter: (type) =>
    set((state) => {
      const next = new Set(state.activeFilters);
      if (next.has(type)) {
        next.delete(type);
      } else {
        next.add(type);
      }
      return { activeFilters: next };
    }),
  setAllFilters: (active) =>
    set({
      activeFilters: active ? new Set<ZoneType>(ALL_ZONE_TYPES) : new Set(),
    }),
  toggleParkingMeters: () =>
    set((state) => ({ showParkingMeters: !state.showParkingMeters })),
}));
