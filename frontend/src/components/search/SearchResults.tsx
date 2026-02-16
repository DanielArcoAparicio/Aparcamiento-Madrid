import type { StreetSearchResult } from "@/types/api";
import { useSearchStore } from "@/stores/searchStore";

interface Props {
  results: StreetSearchResult[];
  onSelect: (result: StreetSearchResult) => void;
}

export function SearchResults({ results, onSelect }: Props) {
  const setIsOpen = useSearchStore((s) => s.setIsOpen);

  return (
    <div className="absolute top-full left-0 right-0 mt-1 bg-white rounded-lg shadow-lg max-h-64 overflow-y-auto z-[2000]">
      {results.map((result, i) => (
        <button
          key={`${result.street_code}-${i}`}
          className="w-full text-left px-4 py-2.5 hover:bg-gray-50 border-b border-gray-100 last:border-0"
          onClick={() => {
            onSelect(result);
            setIsOpen(false);
          }}
        >
          <div className="text-sm font-medium text-gray-800">
            {result.full_name}
          </div>
          <div className="text-xs text-gray-500 mt-0.5">
            {result.district && <span>{result.district}</span>}
            {result.zone_code && result.zone_code !== "0" && (
              <span className="ml-2 px-1.5 py-0.5 bg-blue-50 text-blue-600 rounded text-[10px]">
                SER {result.zone_code}
              </span>
            )}
            {(!result.zone_code || result.zone_code === "0") && (
              <span className="ml-2 px-1.5 py-0.5 bg-yellow-50 text-yellow-600 rounded text-[10px]">
                Libre
              </span>
            )}
          </div>
        </button>
      ))}
    </div>
  );
}
