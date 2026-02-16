import { useMapEvents } from "react-leaflet";
import { useRouteStore } from "@/stores/routeStore";

export function MapClickHandler() {
  const { origin, setOrigin, setDestination } = useRouteStore();

  useMapEvents({
    click: (e) => {
      const point: [number, number] = [e.latlng.lat, e.latlng.lng];
      if (!origin) {
        setOrigin(point);
      } else {
        setDestination(point);
      }
    },
  });

  return null;
}
