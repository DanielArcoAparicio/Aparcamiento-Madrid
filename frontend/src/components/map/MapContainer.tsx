import { MapContainer as LeafletMap, TileLayer, ZoomControl } from "react-leaflet";
import { MADRID_CENTER, MADRID_ZOOM } from "@/utils/mapHelpers";
import { ZoneLayer } from "./ZoneLayer";
import { RouteLayer } from "./RouteLayer";
import { Legend } from "./Legend";
import { MapClickHandler } from "./MapClickHandler";
import "@/styles/map.css";

export function MapView() {
  return (
    <LeafletMap
      center={MADRID_CENTER}
      zoom={MADRID_ZOOM}
      zoomControl={false}
      className="h-full w-full"
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
        url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
        subdomains="abcd"
        maxZoom={20}
      />
      <ZoomControl position="bottomright" />
      <ZoneLayer />
      <RouteLayer />
      <MapClickHandler />
      <Legend />
    </LeafletMap>
  );
}
