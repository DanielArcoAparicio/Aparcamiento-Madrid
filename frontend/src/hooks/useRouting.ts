import { useCallback } from "react";
import { routeApi } from "@/services/routeApi";
import { useRouteStore } from "@/stores/routeStore";

export function useRouting() {
  const {
    origin,
    destination,
    routeMode,
    setCarRoutes,
    setMixedRoutes,
    setIsCalculating,
    setError,
    clearRoutes,
  } = useRouteStore();

  const calculateRoute = useCallback(async () => {
    if (!origin || !destination) return;

    setIsCalculating(true);
    clearRoutes();

    try {
      const params = {
        origin_lat: origin[0],
        origin_lon: origin[1],
        dest_lat: destination[0],
        dest_lon: destination[1],
      };

      if (routeMode === "car") {
        const result = await routeApi.getCarRoute(params);
        setCarRoutes(result.routes);
      } else if (routeMode === "transit") {
        const result = await routeApi.getTransitRoute(params);
        setCarRoutes(result.routes);
      } else {
        const result = await routeApi.getMixedRoute({
          ...params,
          max_walk_km: 1.5,
        });
        if (result.type === "error") {
          setError(result.message || "Error calculando ruta");
        } else {
          setMixedRoutes(result.routes, result.type, result.message);
        }
      }
    } catch (error) {
      console.error("Route calculation failed:", error);
      setError("Error de conexion con el servidor de rutas");
    } finally {
      setIsCalculating(false);
    }
  }, [
    origin,
    destination,
    routeMode,
    setCarRoutes,
    setMixedRoutes,
    setIsCalculating,
    setError,
    clearRoutes,
  ]);

  return { calculateRoute };
}
