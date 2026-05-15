import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

import api from "../api/client";
import { TripFormComponent } from "../components/trip-builder/TripFormComponent";
import type { EndingDraft, StopDraft, TaskBuilderFormState } from "../components/trip-builder/types";
import { usePageToolbar } from "../context/PageToolbarContext";
import type { LookupDriver, LookupGeofence, LookupVehicle, Task } from "../types";
import { toVmsDateTimeLocal } from "../utils/dateTime";

const initialStop = (): StopDraft => ({
  township: "",
  address: "",
  coordinates: "16.8661, 96.1951",
  geofence_id: 0,
});

const initialEnding = (): EndingDraft => ({
  township: "",
  address: "",
  coordinates: "16.8409, 96.1735",
  geofence_id: 0,
});

const initialForm: TaskBuilderFormState = {
  title: "",
  description: "",
  starting_point_name: "HQ",
  starting_point_geofence_id: 0,
  starting_point_address: "",
  starting_point_coordinates: "16.8409, 96.1735",
  vehicle_id: 0,
  driver_id: 0,
  scheduled_at: "",
  stops: [initialStop()],
  ending: initialEnding(),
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

export function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [vehicles, setVehicles] = useState<LookupVehicle[]>([]);
  const [drivers, setDrivers] = useState<LookupDriver[]>([]);
  const [geofences, setGeofences] = useState<LookupGeofence[]>([]);
  const [form, setForm] = useState(initialForm);
  const [submitError, setSubmitError] = useState<string>("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  const townshipOptions = useMemo(
    () => Array.from(new Set(geofences.map((geofence) => geofence.township).filter(Boolean))).sort(),
    [geofences]
  );

  async function load() {
    const [tasksResponse, vehiclesResponse, driversResponse, geofenceResponse] = await Promise.all([
      api.get("/api/tasks"),
      api.get("/api/lookups/vehicles"),
      api.get("/api/lookups/drivers"),
      api.get("/api/lookups/geofences"),
    ]);
    setTasks(tasksResponse.data);
    setVehicles(vehiclesResponse.data);
    setDrivers(driversResponse.data);
    setGeofences(geofenceResponse.data);
  }

  useEffect(() => {
    void load();
  }, []);

  const openNew = useCallback(() => {
    setEditingId(null);
    setForm(initialForm);
    setSubmitError("");
    setShowForm(true);
  }, []);

  usePageToolbar({ label: "New", onClick: openNew });

  function estimatedKmForTask(task: Task) {
    return task.estimated_distance_km;
  }

  function routePointNames(task: Task) {
    return task.stops.slice(0, -1).map((stop) => stop.name);
  }

  function addStop() {
    setForm((current) => ({ ...current, stops: [...current.stops, initialStop()] }));
  }

  function removeStop(index: number) {
    setForm((current) => {
      const nextStops = current.stops.filter((_, stopIndex) => stopIndex !== index);
      return {
        ...current,
        stops: nextStops.length ? nextStops : [initialStop()],
      };
    });
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError("");

    const origin = parseCoordinates(form.starting_point_coordinates);
    if (!origin) {
      setSubmitError("Starting point coordinates must be entered as latitude, longitude.");
      return;
    }

    const ending = parseCoordinates(form.ending.coordinates);
    if (!ending || !form.ending.township.trim()) {
      setSubmitError("Ending point township and coordinates are required.");
      return;
    }

    const routePoints = form.stops
      .map((stop) => {
        const parsed = parseCoordinates(stop.coordinates);
        if (!parsed || !stop.township.trim()) {
          return null;
        }
        return {
          name: stop.township.trim(),
          address: stop.address.trim() || null,
          latitude: parsed.latitude,
          longitude: parsed.longitude,
          geofence_id: stop.geofence_id || null,
        };
      })
      .filter(Boolean);

    if (!form.vehicle_id || !form.driver_id) {
      setSubmitError("Select both vehicle and driver before creating the task.");
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = {
        title: form.title,
        description: form.description || null,
        origin_name: form.starting_point_name,
        origin_address: form.starting_point_address || null,
        origin_latitude: origin.latitude,
        origin_longitude: origin.longitude,
        destination_name: form.ending.township,
        destination_address: form.ending.address || null,
        destination_latitude: ending.latitude,
        destination_longitude: ending.longitude,
        geofence_id: form.ending.geofence_id || null,
        scheduled_at: form.scheduled_at || null,
        vehicle_id: form.vehicle_id,
        driver_id: form.driver_id,
        estimated_distance_km: null,
        stops: routePoints,
      };
      if (editingId) {
        await api.put(`/api/tasks/${editingId}`, payload);
      } else {
        await api.post("/api/tasks", payload);
      }

      setForm(initialForm);
      setEditingId(null);
      setShowForm(false);
      await load();
    } catch (error: any) {
      setSubmitError(error?.response?.data?.detail || "Task creation failed. Check the form values and backend status.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function startEdit(task: Task) {
    setEditingId(task.id);
    setShowForm(true);
    setForm({
      title: task.title,
      description: task.description ?? "",
      starting_point_name: task.origin_name,
      starting_point_geofence_id: 0,
      starting_point_address: task.origin_address ?? "",
      starting_point_coordinates: `${task.origin_latitude}, ${task.origin_longitude}`,
      vehicle_id: task.vehicle_id,
      driver_id: task.driver_id,
      scheduled_at: toVmsDateTimeLocal(task.scheduled_at),
      stops: task.stops.slice(0, -1).map((stop) => ({
        township: stop.name,
        address: stop.address ?? "",
        coordinates: `${stop.latitude}, ${stop.longitude}`,
        geofence_id: stop.geofence_id ?? 0,
      })).length
        ? task.stops.slice(0, -1).map((stop) => ({
            township: stop.name,
            address: stop.address ?? "",
            coordinates: `${stop.latitude}, ${stop.longitude}`,
            geofence_id: stop.geofence_id ?? 0,
          }))
        : [initialStop()],
      ending: {
        township: task.destination_name,
        address: task.destination_address ?? "",
        coordinates: `${task.destination_latitude}, ${task.destination_longitude}`,
        geofence_id: task.geofence_id ?? 0,
      },
    });
  }

  async function deleteTask(taskId: number) {
    await api.delete(`/api/tasks/${taskId}`);
    if (editingId === taskId) {
      setEditingId(null);
      setForm(initialForm);
    }
    await load();
  }

  const filteredTasks = tasks.filter((task) =>
    [task.title, task.origin_name, task.destination_name, routePointNames(task).join(" "), task.status]
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="stack management-page">
      {showForm ? (
      <div className="task-form-shell">
        <TripFormComponent
          form={form}
          vehicles={vehicles}
          drivers={drivers}
          geofences={geofences}
          townshipOptions={townshipOptions as string[]}
          isSubmitting={isSubmitting}
          submitError={submitError}
          onSubmit={handleSubmit}
          onFormChange={setForm}
          onAddStop={addStop}
          onRemoveStop={removeStop}
          submitLabel={editingId ? "Update task" : "Create task"}
          showCancel={true}
          onCancelEdit={() => {
            setEditingId(null);
            setForm(initialForm);
            setSubmitError("");
            setShowForm(false);
          }}
        />
      </div>
      ) : null}

      {!showForm ? (
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Queue</p>
            <h2>Task registry</h2>
          </div>
        </div>
        <div className="table-toolbar">
          <label className="field">
            <span>Search</span>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search title, route, status" />
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Starting point</th>
                <th>Route points</th>
                <th>Ending point</th>
                <th>Status</th>
                <th>Estimated km</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredTasks.map((task) => (
                <tr key={task.id}>
                  <td>{task.title}</td>
                  <td>{task.origin_name}</td>
                  <td>{routePointNames(task).length ? routePointNames(task).join(" -> ") : "-"}</td>
                  <td>{task.destination_name}</td>
                  <td>{task.status}</td>
                  <td>{estimatedKmForTask(task) != null ? estimatedKmForTask(task)?.toFixed(1) : "-"}</td>
                  <td>
                    <div className="inline-actions">
                      <button type="button" className="ghost-button" onClick={() => startEdit(task)}>Edit</button>
                      <button type="button" className="ghost-button" onClick={() => void deleteTask(task.id)}>Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      ) : null}
    </div>
  );
}
