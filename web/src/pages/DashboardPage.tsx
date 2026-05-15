import { useEffect, useState } from "react";
import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";

import api from "../api/client";
import { MetricCard } from "../components/MetricCard";
import type { DashboardMetrics, Task, Trip } from "../types";

export function DashboardPage() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [trips, setTrips] = useState<Trip[]>([]);

  useEffect(() => {
    async function load() {
      const [metricsResponse, tasksResponse, tripsResponse] = await Promise.all([
        api.get("/api/reports/dashboard"),
        api.get("/api/tasks"),
        api.get("/api/trips")
      ]);
      setMetrics(metricsResponse.data);
      setTasks(tasksResponse.data.slice(0, 6));
      setTrips(tripsResponse.data.filter((trip: Trip) => trip.status !== "completed").slice(0, 6));
    }

    void load();
  }, []);

  return (
    <div className="stack">
      <section className="metric-grid">
        <MetricCard label="Active trips" value={metrics?.active_trips ?? "-"} />
        <MetricCard label="Pending tasks" value={metrics?.pending_tasks ?? "-"} />
        <MetricCard label="Vehicles" value={metrics?.total_vehicles ?? "-"} />
        <MetricCard label="Open alerts" value={metrics?.unresolved_alerts ?? "-"} />
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Live map</p>
            <h2>Assigned destinations</h2>
          </div>
        </div>
        <MapContainer center={[16.8661, 96.1951]} zoom={11} style={{ height: 280, width: "100%" }}>
          <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {tasks.map((task) => (
            <Marker key={task.id} position={[task.destination_latitude, task.destination_longitude]}>
              <Popup>
                {task.title}
                <br />
                {task.destination_name}
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </section>

      <div className="two-column">
        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Trips</p>
              <h2>Current lifecycle</h2>
            </div>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Trip</th>
                  <th>Status</th>
                  <th>Actual km</th>
                  <th>Deviation</th>
                </tr>
              </thead>
              <tbody>
                {trips.map((trip) => (
                  <tr key={trip.id}>
                    <td>#{trip.id}</td>
                    <td>{trip.status}</td>
                    <td>{trip.actual_distance_km.toFixed(1)}</td>
                    <td>{trip.deviation_percent.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Tasks</p>
              <h2>Recent assignments</h2>
            </div>
          </div>
          <div className="task-list">
            {tasks.map((task) => (
              <article key={task.id} className="task-card">
                <div>
                  <strong>{task.title}</strong>
                  <p>{task.origin_name} to {task.destination_name}</p>
                </div>
                <span className="status-pill">{task.status}</span>
              </article>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
