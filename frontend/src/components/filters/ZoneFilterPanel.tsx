import { useFilterStore } from "@/stores/filterStore";
import { ZONE_COLORS, ZONE_LABELS, ALL_ZONE_TYPES } from "@/utils/colors";
import type { ZoneType } from "@/types/zone";

const FILTER_TYPES: ZoneType[] = [
  "ser_verde",
  "ser_azul",
  "zbedep",
];

export function ZoneFilterPanel() {
  const { activeFilters, toggleFilter, setAllFilters, showParkingMeters, toggleParkingMeters } =
    useFilterStore();

  const allActive = activeFilters.size === ALL_ZONE_TYPES.length;
  const noneActive = activeFilters.size === 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wide">Capas</h3>
        <button
          onClick={() => setAllFilters(noneActive || !allActive)}
          className="text-[11px] text-blue-600 hover:text-blue-800 font-medium"
        >
          {allActive ? "Ocultar" : "Mostrar todo"}
        </button>
      </div>
      <div className="space-y-0.5">
        {FILTER_TYPES.map((type: ZoneType) => (
          <label
            key={type}
            className="flex items-center gap-2.5 cursor-pointer py-1.5 px-2 -mx-2 rounded-md hover:bg-gray-50 transition-colors"
          >
            <input
              type="checkbox"
              checked={activeFilters.has(type)}
              onChange={() => toggleFilter(type)}
              className="sr-only"
            />
            <span
              className={`w-4 h-4 rounded flex items-center justify-center shrink-0 transition-all ${
                activeFilters.has(type) ? "" : "border-2 border-gray-300"
              }`}
              style={{
                backgroundColor: activeFilters.has(type) ? ZONE_COLORS[type] : "transparent",
              }}
            >
              {activeFilters.has(type) && (
                <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                </svg>
              )}
            </span>
            <span className="text-[13px] text-gray-700">{ZONE_LABELS[type]}</span>
          </label>
        ))}
      </div>
      <div className="mt-2 pt-2 border-t border-gray-100">
        <label className="flex items-center gap-2.5 cursor-pointer py-1.5 px-2 -mx-2 rounded-md hover:bg-gray-50 transition-colors">
          <input
            type="checkbox"
            checked={showParkingMeters}
            onChange={toggleParkingMeters}
            className="sr-only"
          />
          <span
            className={`w-4 h-4 rounded flex items-center justify-center shrink-0 transition-all ${
              showParkingMeters ? "bg-gray-600" : "border-2 border-gray-300"
            }`}
          >
            {showParkingMeters && (
              <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
              </svg>
            )}
          </span>
          <span className="text-[13px] text-gray-700">Parquimetros</span>
        </label>
      </div>
    </div>
  );
}
