import { useRouteStore } from "@/stores/routeStore";
import { useRouting } from "@/hooks/useRouting";
import { useGeolocation } from "@/hooks/useGeolocation";
import { RouteResults } from "./RouteResults";

export function RoutingPanel() {
  const {
    origin,
    destination,
    routeMode,
    isCalculating,
    setOrigin,
    setDestination,
    setRouteMode,
    clearRoutes,
  } = useRouteStore();
  const { calculateRoute } = useRouting();
  const { position, requestPosition, loading: geoLoading } = useGeolocation();

  const handleUseMyLocation = () => {
    if (position) {
      setOrigin(position);
    } else {
      requestPosition();
    }
  };

  // Auto-set origin when geolocation completes
  if (position && !origin) {
    setOrigin(position);
  }

  return (
    <div>
      <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-3">
        Calcular Ruta
      </h3>

      {/* Route mode selector */}
      <div className="flex gap-1 mb-3 bg-gray-100 rounded-full p-1">
        {(["car", "transit", "mixed"] as const).map((mode) => (
          <button
            key={mode}
            onClick={() => setRouteMode(mode)}
            className={`flex-1 py-1.5 text-[12px] rounded-full font-medium transition-all ${
              routeMode === mode
                ? "bg-white text-blue-600 shadow-sm"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            {mode === "car" && "Coche"}
            {mode === "transit" && "A pie"}
            {mode === "mixed" && "Mixto"}
          </button>
        ))}
      </div>

      {/* Origin */}
      <div className="mb-2">
        <label className="text-[11px] text-gray-500 mb-1 block">Origen</label>
        <div className="flex gap-2">
          <div className="flex-1 px-3 py-2 text-[12px] bg-gray-50 rounded-lg border border-gray-200 truncate text-gray-600">
            {origin
              ? `${origin[0].toFixed(5)}, ${origin[1].toFixed(5)}`
              : "Haz clic en el mapa"}
          </div>
          <button
            onClick={handleUseMyLocation}
            disabled={geoLoading}
            className="px-3 py-1.5 text-[11px] bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 whitespace-nowrap font-medium"
            title="Usar mi ubicacion"
          >
            {geoLoading ? "..." : "Mi ubicacion"}
          </button>
        </div>
      </div>

      {/* Destination */}
      <div className="mb-3">
        <label className="text-[11px] text-gray-500 mb-1 block">Destino</label>
        <div className="px-3 py-2 text-[12px] bg-gray-50 rounded-lg border border-gray-200 truncate text-gray-600">
          {destination
            ? `${destination[0].toFixed(5)}, ${destination[1].toFixed(5)}`
            : "Haz clic en el mapa"}
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={calculateRoute}
          disabled={!origin || !destination || isCalculating}
          className="flex-1 py-2.5 text-[13px] font-medium text-white bg-blue-600 rounded-full hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
        >
          {isCalculating ? "Calculando..." : "Calcular ruta"}
        </button>
        <button
          onClick={() => {
            setOrigin(null);
            setDestination(null);
            clearRoutes();
          }}
          className="px-4 py-2.5 text-[13px] text-gray-600 bg-gray-100 rounded-full hover:bg-gray-200 font-medium"
        >
          Limpiar
        </button>
      </div>

      <RouteResults />
    </div>
  );
}
