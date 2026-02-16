import { useRouteStore } from "@/stores/routeStore";
import { formatDuration, formatDistance } from "@/utils/formatters";

export function RouteResults() {
  const {
    carRoutes,
    mixedRoutes,
    mixedRouteType,
    mixedMessage,
    routeMode,
    selectedRouteIndex,
    setSelectedRouteIndex,
    error,
  } = useRouteStore();

  if (error) {
    return (
      <div className="mt-3 pt-3 border-t border-gray-100">
        <div className="p-3 bg-red-50 rounded-lg text-[12px] text-red-600">
          {error}
        </div>
      </div>
    );
  }

  if (routeMode === "mixed" && mixedRoutes.length > 0) {
    return (
      <div className="mt-3 pt-3 border-t border-gray-100">
        {/* Message banner */}
        {mixedMessage && (
          <div
            className={`p-2.5 rounded-lg text-[11px] mb-2 ${
              mixedRouteType === "direct"
                ? "bg-green-50 text-green-700"
                : mixedRouteType === "direct_fallback"
                  ? "bg-yellow-50 text-yellow-700"
                  : "bg-blue-50 text-blue-700"
            }`}
          >
            {mixedMessage}
          </div>
        )}

        <h4 className="text-xs font-semibold text-gray-500 mb-2">
          {mixedRouteType === "direct"
            ? "Ruta directa"
            : `Rutas mixtas (${mixedRoutes.length})`}
        </h4>
        <div className="space-y-2">
          {mixedRoutes.map((route, i) => (
            <button
              key={route.rank}
              onClick={() => setSelectedRouteIndex(i)}
              className={`w-full text-left p-3 rounded-lg border transition-all ${
                selectedRouteIndex === i
                  ? "border-blue-300 bg-blue-50"
                  : "border-gray-200 hover:border-gray-300"
              }`}
            >
              <div className="flex justify-between items-start">
                <span className="text-xs font-medium text-gray-700">
                  Ruta {route.rank}
                </span>
                <span className="text-xs font-semibold text-blue-600">
                  {formatDuration(route.total_duration_seconds)}
                </span>
              </div>
              <div className="mt-1 text-xs text-gray-500">
                {formatDistance(route.total_distance_meters)} total
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full">
                  Coche: {formatDuration(route.car_leg.duration_seconds)}
                  {" · "}
                  {formatDistance(route.car_leg.distance_meters)}
                </span>
                {route.walk_leg && (
                  <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 bg-green-100 text-green-700 rounded-full">
                    Andando: {formatDuration(route.walk_leg.duration_seconds)}
                    {" · "}
                    {formatDistance(route.walk_leg.distance_meters)}
                  </span>
                )}
              </div>
              {route.parking_point && route.walk_leg && (
                <div className="mt-1.5 text-[10px] text-amber-600 flex items-center gap-1">
                  <span className="inline-block w-3 h-3 bg-amber-400 rounded-full text-white text-[8px] font-bold text-center leading-3">
                    P
                  </span>
                  {route.parking_point.label}
                  {route.parking_point.distance_to_dest_m &&
                    ` (${formatDistance(route.parking_point.distance_to_dest_m)} al destino)`}
                </div>
              )}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (carRoutes.length > 0) {
    return (
      <div className="mt-3 pt-3 border-t border-gray-100">
        <h4 className="text-xs font-semibold text-gray-500 mb-2">
          Rutas encontradas
        </h4>
        <div className="space-y-2">
          {carRoutes.map((route, i) => (
            <button
              key={i}
              onClick={() => setSelectedRouteIndex(i)}
              className={`w-full text-left p-3 rounded-lg border transition-all ${
                selectedRouteIndex === i
                  ? "border-blue-300 bg-blue-50"
                  : "border-gray-200 hover:border-gray-300"
              }`}
            >
              <div className="flex justify-between">
                <span className="text-xs font-medium text-gray-700">
                  Ruta {i + 1}
                </span>
                <span className="text-xs font-semibold text-blue-600">
                  {formatDuration(route.duration_seconds)}
                </span>
              </div>
              <div className="text-xs text-gray-500 mt-0.5">
                {formatDistance(route.distance_meters)}
              </div>
            </button>
          ))}
        </div>
      </div>
    );
  }

  return null;
}
