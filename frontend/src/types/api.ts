export interface StreetSearchResult {
  street_code: string;
  full_name: string;
  district: string | null;
  neighborhood: string | null;
  zone_code: string | null;
  lat: number | null;
  lon: number | null;
  score: number | null;
}
