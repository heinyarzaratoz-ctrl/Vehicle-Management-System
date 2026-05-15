import { MapContainer, Marker, Popup, Polyline, TileLayer } from "react-leaflet";

import type { EndingDraft, StopDraft } from "./types";

type TripMapComponentProps = {
  startingPointName: string;
  startingCoordinates: string;
  stops: StopDraft[];
  ending: EndingDraft;
};

function parseCoordinates(value: string) {
  const parts = value.split(",").map((item) => item.trim());
  if (parts.length !== 2) {
    return null;
  }
  const latitude = Number(parts[0]);
  const longitude = Number(parts[1]);
  if (Number.isNaN(latitude) || Number.isNaN(longitude)) {
    return null;
  }
  return { latitude, longitude };
}

export function TripMapComponent({
  startingPointName,
  startingCoordinates,
  stops,
  ending,
}: TripMapComponentProps) {
  const start = parseCoordinates(startingCoordinates);
  const endingPoint = parseCoordinates(ending.coordinates);

  const routePoints = [
    start
      ? {
          label: `Start: ${startingPointName || "Starting point"}`,
          latitude: start.latitude,
          longitude: start.longitude,
        }
      : null,
    ...stops
      .map((stop, index) => {
        const parsed = parseCoordinates(stop.coordinates);
        if (!parsed) return null;
        return {
          label: `Stop ${index + 1}: ${stop.township || "Route point"}`,
          latitude: parsed.latitude,
          longitude: parsed.longitude,
        };
      })
      .filter(Boolean),
    endingPoint
      ? {
          label: `End: ${ending.township || "Ending point"}`,
          latitude: endingPoint.latitude,
          longitude: endingPoint.longitude,
        }
      : null,
  ].filter(Boolean) as { label: string; latitude: number; longitude: number }[];

  const center = routePoints[0]
    ? ([routePoints[0].latitude, routePoints[0].longitude] as [number, number])
    : ([16.8661, 96.1951] as [number, number]);

  const polyline = routePoints.map((point) => [point.latitude, point.longitude] as [number, number]);

  return (
    <section className="panel trip-map-card">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Live Draft</p>
          <h2>Trip route preview</h2>
          <p>Review the full route flow before assigning the trip to the driver.</p>
        </div>
      </div>
      <div className="trip-map-frame">
        <MapContainer center={center} zoom={12} scrollWheelZoom className="trip-map-canvas">
          <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {polyline.length > 1 ? <Polyline positions={polyline} pathOptions={{ color: "#3fa9f5", weight: 4 }} /> : null}
          {routePoints.map((point) => (
            <Marker key={`${point.label}-${point.latitude}-${point.longitude}`} position={[point.latitude, point.longitude]}>
              <Popup>{point.label}</Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </section>
  );
}
