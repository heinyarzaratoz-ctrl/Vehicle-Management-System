import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import api from "../api/client";
import type { Trip } from "../types";
import { formatVmsDateTime } from "../utils/dateTime";

export function TripsPage() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    let timer: number | undefined;

    async function load() {
      const response = await api.get("/api/trips");
      const nextTrips = response.data as Trip[];
      setTrips(nextTrips);
      const hasActiveTrip = nextTrips.some((trip) => trip.status === "started" || trip.status === "arrived");
      if (hasActiveTrip) {
        timer = window.setTimeout(load, 10000);
      }
    }

    void load();
    return () => {
      if (timer) window.clearTimeout(timer);
    };
  }, []);

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Lifecycle</p>
          <h2>Trip monitor</h2>
        </div>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Date</th>
              <th>Vehicle Plate</th>
              <th>Driver Name</th>
              <th>Status</th>
              <th>Actual km</th>
              <th>Verified km</th>
              <th>Deviation</th>
            </tr>
          </thead>
          <tbody>
            {trips.map((trip) => (
              <tr key={trip.id} className="click-row" onClick={() => navigate(`/trips/${trip.id}`)}>
                <td>#{trip.id}</td>
                <td>{formatVmsDateTime(trip.scheduled_at ?? trip.started_at ?? trip.completed_at)}</td>
                <td>{trip.vehicle_plate ?? "-"}</td>
                <td>{trip.driver_name ?? "-"}</td>
                <td>{trip.status}</td>
                <td>{trip.actual_distance_km.toFixed(2)}</td>
                <td>{trip.verified_distance_km?.toFixed(2) ?? "-"}</td>
                <td>{trip.deviation_percent.toFixed(2)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="helper-text">Click a trip row to open the live map and route progress.</p>
    </section>
  );
}
