import { create } from "zustand";
import type { MixedRouteResult, RouteLeg } from "@/types/route";

type RouteMode = "car" | "transit" | "mixed";

interface RouteState {
  origin: [number, number] | null;
  destination: [number, number] | null;
  routeMode: RouteMode;
  carRoutes: RouteLeg[];
  mixedRoutes: MixedRouteResult[];
  mixedRouteType: string | null;
  mixedMessage: string | null;
  selectedRouteIndex: number;
  isCalculating: boolean;
  error: string | null;
  setOrigin: (point: [number, number] | null) => void;
  setDestination: (point: [number, number] | null) => void;
  setRouteMode: (mode: RouteMode) => void;
  setCarRoutes: (routes: RouteLeg[]) => void;
  setMixedRoutes: (routes: MixedRouteResult[], type?: string, message?: string) => void;
  setSelectedRouteIndex: (index: number) => void;
  setIsCalculating: (calculating: boolean) => void;
  setError: (error: string | null) => void;
  clearRoutes: () => void;
}

export const useRouteStore = create<RouteState>((set) => ({
  origin: null,
  destination: null,
  routeMode: "mixed",
  carRoutes: [],
  mixedRoutes: [],
  mixedRouteType: null,
  mixedMessage: null,
  selectedRouteIndex: 0,
  isCalculating: false,
  error: null,
  setOrigin: (origin) => set({ origin }),
  setDestination: (destination) => set({ destination }),
  setRouteMode: (routeMode) => set({ routeMode }),
  setCarRoutes: (carRoutes) => set({ carRoutes, error: null }),
  setMixedRoutes: (mixedRoutes, type, message) =>
    set({ mixedRoutes, mixedRouteType: type || null, mixedMessage: message || null, error: null }),
  setSelectedRouteIndex: (selectedRouteIndex) => set({ selectedRouteIndex }),
  setIsCalculating: (isCalculating) => set({ isCalculating }),
  setError: (error) => set({ error }),
  clearRoutes: () =>
    set({
      carRoutes: [],
      mixedRoutes: [],
      mixedRouteType: null,
      mixedMessage: null,
      selectedRouteIndex: 0,
      error: null,
    }),
}));
