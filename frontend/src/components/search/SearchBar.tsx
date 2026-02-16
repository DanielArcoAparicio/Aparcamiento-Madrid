import { useRef, useEffect } from "react";
import { useSearchStore } from "@/stores/searchStore";
import { useStreetSearch } from "@/hooks/useStreetSearch";
import { useMapStore } from "@/stores/mapStore";
import { SearchResults } from "./SearchResults";

export function SearchBar() {
  const { query, setQuery, isOpen, setIsOpen, clear } = useSearchStore();
  const { data: results } = useStreetSearch(query);
  const setCenter = useMapStore((s) => s.setCenter);
  const setZoom = useMapStore((s) => s.setZoom);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (results && results.length > 0) {
      setIsOpen(true);
    }
  }, [results, setIsOpen]);

  const handleSelect = (result: {
    lat: number | null;
    lon: number | null;
  }) => {
    if (result.lat && result.lon) {
      setCenter([result.lat, result.lon]);
      setZoom(17);
    }
    clear();
  };

  return (
    <div className="relative">
      <div className="flex items-center bg-white rounded-full" style={{ boxShadow: "0 1px 4px rgba(0,0,0,0.12)" }}>
        <svg
          className="w-4 h-4 ml-4 text-gray-400 shrink-0"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
          />
        </svg>
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => results && results.length > 0 && setIsOpen(true)}
          placeholder="Buscar calle en Madrid..."
          className="w-full px-3 py-2.5 text-[13px] rounded-full outline-none bg-transparent text-gray-800 placeholder-gray-400"
        />
        {query && (
          <button
            onClick={clear}
            className="mr-3 text-gray-400 hover:text-gray-600 shrink-0"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
      </div>
      {isOpen && results && results.length > 0 && (
        <SearchResults results={results} onSelect={handleSelect} />
      )}
    </div>
  );
}
