import { useEffect, useMemo, useState } from "react";
import { CircleMarker, MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from "react-leaflet";
import { useParams } from "react-router-dom";

import api from "../api/client";
import type { GpsPoint, TripDetail } from "../types";
import { formatVmsDateTime } from "../utils/dateTime";

function websocketBaseUrl() {
  const baseUrl = api.defaults.baseURL ?? window.location.origin;
  const url = new URL(baseUrl, window.location.origin);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString().replace(/\/$/, "");
}

type GpsLocationEvent = {
  type: "gps_location";
  trip_id: number;
  location: GpsPoint;
};

function LiveMapCenter({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, map.getZoom(), { animate: true });
  }, [center, map]);
  return null;
}

function routeToLeafletPositions(coordinates?: [number, number][] | null): [number, number][] {
  return (coordinates ?? [])
    .filter(([longitude, latitude]) => Number.isFinite(latitude) && Number.isFinite(longitude))
    .map(([longitude, latitude]) => [latitude, longitude]);
}

function gpsTrailPositions(points: GpsPoint[]): [number, number][] {
  return points
    .filter((point) => Number.isFinite(point.latitude) && Number.isFinite(point.longitude))
    .map((point) => [point.latitude, point.longitude]);
}

function formatDurationMinutes(minutes?: number | null) {
  if (!minutes || !Number.isFinite(minutes)) return "-";
  const totalMinutes = Math.round(minutes);
  const hours = Math.floor(totalMinutes / 60);
  const remainingMinutes = totalMinutes % 60;
  if (!hours) return `${remainingMinutes} min`;
  if (!remainingMinutes) return `${hours} hr`;
  return `${hours} hr ${remainingMinutes} min`;
}

export function TripDetailPage() {
  const { tripId } = useParams();
  const [trip, setTrip] = useState<TripDetail | null>(null);

  useEffect(() => {
    let timer: number | undefined;

    async function load() {
      if (!tripId) return;
      const response = await api.get(`/api/trips/${tripId}`);
      const nextTrip = response.data as TripDetail;
      setTrip(nextTrip);
      if (nextTrip.status !== "completed") {
        timer = window.setTimeout(load, 10000);
      }
    }

    void load();
    return () => {
      if (timer) window.clearTimeout(timer);
    };
  }, [tripId]);

  useEffect(() => {
    if (!tripId) return;
    const token = localStorage.getItem("vms_token");
    if (!token) return;

    const socket = new WebSocket(`${websocketBaseUrl()}/ws/trips/${tripId}?token=${encodeURIComponent(token)}`);
    const pingTimer = window.setInterval(() => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ type: "ping" }));
      }
    }, 25000);

    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data) as GpsLocationEvent | { type: string };
      if (payload.type !== "gps_location") {
        return;
      }
      const gpsEvent = payload as GpsLocationEvent;
      if (String(gpsEvent.trip_id) !== tripId) {
        return;
      }
      setTrip((current) => {
        if (!current) return current;
        return {
          ...current,
          latest_location: gpsEvent.location,
          gps_points: [...current.gps_points, gpsEvent.location],
        };
      });
    };

    return () => {
      window.clearInterval(pingTimer);
      socket.close();
    };
  }, [tripId]);

  const mapCenter = useMemo<[number, number]>(() => {
    if (trip?.latest_location) {
      return [trip.latest_location.latitude, trip.latest_location.longitude];
    }
    if (trip?.stops?.length) {
      return [trip.stops[0].latitude, trip.stops[0].longitude];
    }
    return [16.8661, 96.1951];
  }, [trip]);

  const plannedRoute = useMemo(
    () => routeToLeafletPositions(trip?.route_polyline?.coordinates),
    [trip?.route_polyline]
  );

  const gpsTrail = useMemo(() => gpsTrailPositions(trip?.gps_points ?? []), [trip?.gps_points]);

  if (!trip) {
    return <section className="panel"><h2>Loading trip map...</h2></section>;
  }

  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Live Tracking</p>
            <h2>Trip #{trip.id}</h2>
          </div>
        </div>
        <div className="trip-summary-grid">
          <div><strong>Task</strong><p>{trip.task_title}</p></div>
          <div><strong>Driver</strong><p>{trip.driver_name ?? "-"}</p></div>
          <div><strong>Vehicle</strong><p>{trip.vehicle_plate ?? "-"}</p></div>
          <div><strong>Status</strong><p>{trip.status}</p></div>
          <div><strong>Stop Progress</strong><p>{trip.current_stop_order} / {trip.total_stops}</p></div>
          <div><strong>Planned Distance</strong><p>{trip.verified_distance_km?.toFixed(2) ?? "-"} km</p></div>
          <div><strong>Estimated Time</strong><p>{formatDurationMinutes(trip.route_polyline?.duration_minutes)}</p></div>
          <div><strong>Actual KM</strong><p>{trip.actual_distance_km.toFixed(2)} km</p></div>
          <div><strong>Last Ping</strong><p>{formatVmsDateTime(trip.latest_location?.recorded_at)}</p></div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Map</p>
            <h2>Real-time location</h2>
          </div>
        </div>
        <MapContainer center={mapCenter} zoom={12} style={{ height: 420, width: "100%" }}>
          <LiveMapCenter center={mapCenter} />
          <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {plannedRoute.length > 1 ? (
            <Polyline positions={plannedRoute} pathOptions={{ color: "#3fa9f5", opacity: 0.8, weight: 5 }} />
          ) : null}
          {gpsTrail.length > 1 ? (
            <Polyline positions={gpsTrail} pathOptions={{ color: "#111111", opacity: 0.75, weight: 4, dashArray: "6 8" }} />
          ) : null}
          {trip.stops.map((stop) => (
            <Marker key={stop.id} position={[stop.latitude, stop.longitude]}>
              <Popup>
                Stop {stop.stop_order}: {stop.name}
              </Popup>
            </Marker>
          ))}
          {trip.latest_location ? (
            <CircleMarker
              center={[trip.latest_location.latitude, trip.latest_location.longitude]}
              pathOptions={{ color: "#ffffff", fillColor: "#1f8fef", fillOpacity: 1, weight: 3 }}
              radius={10}
            >
              <Popup>
                Latest driver location
                <br />
                {formatVmsDateTime(trip.latest_location.recorded_at)}
              </Popup>
            </CircleMarker>
          ) : null}
        </MapContainer>
        <div className="map-legend">
          <span><i className="legend-line planned" /> Planned route</span>
          <span><i className="legend-line actual" /> GPS trail</span>
          <span><i className="legend-dot" /> Latest driver location</span>
        </div>
        <p className="helper-text">
          Planned route: {trip.verified_distance_km?.toFixed(2) ?? "-"} km, {formatDurationMinutes(trip.route_polyline?.duration_minutes)} estimated.
          Actual KM is finalized from the driver&apos;s final odometer when the trip is completed.
        </p>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Stops</p>
            <h2>Route progress</h2>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Order</th>
                <th>Stop Name</th>
                <th>Status</th>
                <th>Completed At</th>
              </tr>
            </thead>
            <tbody>
              {trip.stops.map((stop, index) => {
                const isEndingPoint = index === trip.stops.length - 1;
                const status = isEndingPoint
                  ? trip.status === "completed"
                    ? "Completed"
                    : "Ending point"
                  : stop.completed_at
                    ? "Completed"
                    : trip.current_stop_order === stop.stop_order && trip.status !== "completed"
                      ? "Current"
                      : "Pending";
                return (
                <tr key={stop.id}>
                  <td>{stop.stop_order}</td>
                  <td>{isEndingPoint ? `${stop.name} (Ending point)` : stop.name}</td>
                  <td>{status}</td>
                  <td>{isEndingPoint ? formatVmsDateTime(trip.completed_at) : formatVmsDateTime(stop.completed_at)}</td>
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
