import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import { useRouteStore } from "@/stores/routeStore";

const parkingIcon = L.divIcon({
  html: '<div style="background:#eab308;color:white;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:14px;border:2px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.3)">P</div>',
  className: "",
  iconSize: [28, 28],
  iconAnchor: [14, 14],
});

const originIcon = L.divIcon({
  html: '<div style="background:#3b82f6;width:14px;height:14px;border-radius:50%;border:3px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.3)"></div>',
  className: "",
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

const destIcon = L.divIcon({
  html: '<div style="background:#ef4444;width:14px;height:14px;border-radius:50%;border:3px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.3)"></div>',
  className: "",
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

export function RouteLayer() {
  const map = useMap();
  const layerRef = useRef<L.LayerGroup>(L.layerGroup());
  const {
    carRoutes,
    mixedRoutes,
    selectedRouteIndex,
    routeMode,
    origin,
    destination,
  } = useRouteStore();

  useEffect(() => {
    const group = layerRef.current;
    group.clearLayers();
    group.addTo(map);

    // Add origin/destination markers if set
    if (origin) {
      L.marker([origin[0], origin[1]], { icon: originIcon })
        .bindPopup("Origen")
        .addTo(group);
    }
    if (destination) {
      L.marker([destination[0], destination[1]], { icon: destIcon })
        .bindPopup("Destino")
        .addTo(group);
    }

    if (routeMode === "mixed" && mixedRoutes.length > 0) {
      const route = mixedRoutes[selectedRouteIndex] || mixedRoutes[0];
      if (!route) return;

      // Car leg - blue solid
      if (route.car_leg?.geometry) {
        const carLayer = L.geoJSON(route.car_leg.geometry as GeoJSON.GeoJsonObject, {
          style: { color: "#3b82f6", weight: 5, opacity: 0.85 },
        });
        carLayer.addTo(group);
      }

      // Parking point marker
      if (route.parking_point) {
        const marker = L.marker(
          [route.parking_point.lat, route.parking_point.lon],
          { icon: parkingIcon }
        );
        const walkDist = route.parking_point.distance_to_dest_m;
        const popupText = walkDist
          ? `<strong>${route.parking_point.label}</strong><br/>A ${Math.round(walkDist)}m del destino`
          : `<strong>${route.parking_point.label}</strong>`;
        marker.bindPopup(popupText);
        marker.addTo(group);
      }

      // Walk leg - green dashed
      if (route.walk_leg?.geometry) {
        const walkLayer = L.geoJSON(route.walk_leg.geometry as GeoJSON.GeoJsonObject, {
          style: {
            color: "#22c55e",
            weight: 4,
            opacity: 0.85,
            dashArray: "8 6",
          },
        });
        walkLayer.addTo(group);
      }

      // Fit map to show entire route
      const allBounds: L.LatLng[] = [];
      if (route.car_leg?.geometry?.coordinates) {
        for (const coord of route.car_leg.geometry.coordinates) {
          allBounds.push(L.latLng(coord[1], coord[0]));
        }
      }
      if (route.walk_leg?.geometry?.coordinates) {
        for (const coord of route.walk_leg.geometry.coordinates) {
          allBounds.push(L.latLng(coord[1], coord[0]));
        }
      }
      if (allBounds.length > 1) {
        map.fitBounds(L.latLngBounds(allBounds), { padding: [50, 50] });
      }
    } else if (carRoutes.length > 0) {
      // Car or transit only routes
      const route = carRoutes[selectedRouteIndex] || carRoutes[0];
      if (route?.geometry) {
        const color = routeMode === "car" ? "#3b82f6" : "#22c55e";
        const layer = L.geoJSON(route.geometry as GeoJSON.GeoJsonObject, {
          style: { color, weight: 5, opacity: 0.85 },
        });
        layer.addTo(group);

        // Fit bounds
        if (route.geometry.coordinates?.length > 1) {
          const bounds = route.geometry.coordinates.map(
            (c: number[]) => L.latLng(c[1], c[0])
          );
          map.fitBounds(L.latLngBounds(bounds), { padding: [50, 50] });
        }
      }
    }

    return () => {
      group.clearLayers();
    };
  }, [
    map,
    carRoutes,
    mixedRoutes,
    selectedRouteIndex,
    routeMode,
    origin,
    destination,
  ]);

  return null;
}
