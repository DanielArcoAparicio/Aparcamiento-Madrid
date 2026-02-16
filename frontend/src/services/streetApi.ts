import { apiFetch } from "./api";
import type { StreetSearchResult } from "@/types/api";

export const streetApi = {
  search(q: string, limit = 10): Promise<StreetSearchResult[]> {
    return apiFetch("/streets/search", { q, limit });
  },

  getDetail(streetCode: string): Promise<Record<string, unknown>> {
    return apiFetch(`/streets/${streetCode}`);
  },
};
