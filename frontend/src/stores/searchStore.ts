import { create } from "zustand";
import type { StreetSearchResult } from "@/types/api";

interface SearchState {
  query: string;
  results: StreetSearchResult[];
  isOpen: boolean;
  setQuery: (query: string) => void;
  setResults: (results: StreetSearchResult[]) => void;
  setIsOpen: (open: boolean) => void;
  clear: () => void;
}

export const useSearchStore = create<SearchState>((set) => ({
  query: "",
  results: [],
  isOpen: false,
  setQuery: (query) => set({ query }),
  setResults: (results) => set({ results }),
  setIsOpen: (isOpen) => set({ isOpen }),
  clear: () => set({ query: "", results: [], isOpen: false }),
}));
