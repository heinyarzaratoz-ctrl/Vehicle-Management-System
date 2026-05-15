import { FormEvent, useEffect, useMemo, useState } from "react";

import api from "../api/client";
import { TripFormComponent } from "../components/trip-builder/TripFormComponent";
import type { EndingDraft, StopDraft, TaskBuilderFormState } from "../components/trip-builder/types";
import type { LookupDriver, LookupGeofence, LookupVehicle, VehicleRequest } from "../types";
import { formatVmsDateTime, toVmsDateTimeLocal } from "../utils/dateTime";

type RouteGroup = {
  key: string;
  label: string;
  items: VehicleRequest[];
};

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

const initialTaskForm: TaskBuilderFormState = {
  title: "",
  description: "",
  starting_point_name: "",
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

function routeLabel(request: VehicleRequest) {
  const stops = request.stop_points?.length ? ` via ${request.stop_points.join(", ")}` : "";
  return `${request.origin_name}${stops} -> ${request.destination_name}`;
}

function arrangementKey(items: VehicleRequest[]) {
  return items.length === 1 ? `request-${items[0].id}` : `bulk-${items.map((item) => item.id).sort((left, right) => left - right).join("-")}`;
}

export function VehicleRequestsPage() {
  const [requests, setRequests] = useState<VehicleRequest[]>([]);
  const [vehicles, setVehicles] = useState<LookupVehicle[]>([]);
  const [drivers, setDrivers] = useState<LookupDriver[]>([]);
  const [geofences, setGeofences] = useState<LookupGeofence[]>([]);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [arrangingGroup, setArrangingGroup] = useState<RouteGroup | null>(null);
  const [taskForm, setTaskForm] = useState<TaskBuilderFormState>(initialTaskForm);
  const [adminNote, setAdminNote] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState("");

  async function load() {
    const [requestsResponse, vehiclesResponse, driversResponse, geofencesResponse] = await Promise.all([
      api.get("/api/vehicle-requests"),
      api.get("/api/lookups/vehicles"),
      api.get("/api/lookups/drivers"),
      api.get("/api/lookups/geofences"),
    ]);
    setRequests(requestsResponse.data);
    setVehicles(vehiclesResponse.data);
    setDrivers(driversResponse.data);
    setGeofences(geofencesResponse.data);
  }

  useEffect(() => {
    void load();
  }, []);

  const pendingRequests = useMemo(() => requests.filter((request) => request.status === "pending"), [requests]);
  const selectedRequests = useMemo(
    () => pendingRequests.filter((request) => selectedIds.has(request.id)),
    [pendingRequests, selectedIds]
  );
  const townshipOptions = useMemo(
    () => Array.from(new Set(geofences.map((geofence) => geofence.township).filter(Boolean))).sort(),
    [geofences]
  );

  function toggleRequest(requestId: number) {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(requestId)) {
        next.delete(requestId);
      } else {
        next.add(requestId);
      }
      return next;
    });
  }

  function toggleAllPending() {
    setSelectedIds((current) => {
      const next = new Set(current);
      const allSelected = pendingRequests.length > 0 && pendingRequests.every((item) => next.has(item.id));
      for (const item of pendingRequests) {
        if (allSelected) {
          next.delete(item.id);
        } else {
          next.add(item.id);
        }
      }
      return next;
    });
  }

  function openArrangement(items: VehicleRequest[]) {
    if (!items.length) {
      setMessage("Select request forms before arranging a task.");
      return;
    }
    const first = items[0];
    setSubmitError("");
    setMessage("");
    setArrangingGroup({
      key: arrangementKey(items),
      label: items.length === 1 ? routeLabel(items[0]) : `${items.length} selected request forms`,
      items,
    });
    setTaskForm({
      ...initialTaskForm,
      title: items.length === 1 ? `VR-${first.id} - ${first.purpose}` : `Request group ${items.map((request) => `VR-${request.id}`).join(", ")}`,
      description: items
        .map((request) => `${request.requester_name ?? request.requestor_name ?? "Requestor"}: ${request.purpose}`)
        .join("\n"),
      starting_point_name: first.origin_name,
      starting_point_address: first.origin_address ?? "",
      scheduled_at: toVmsDateTimeLocal(first.requested_at),
      stops: first.stop_points?.length
        ? first.stop_points.map((stop) => ({
            ...initialStop(),
            township: stop,
          }))
        : [initialStop()],
      ending: {
        ...initialEnding(),
        township: first.destination_name,
        address: first.destination_address ?? "",
      },
    });
  }

  function addStop() {
    setTaskForm((current) => ({ ...current, stops: [...current.stops, initialStop()] }));
  }

  function removeStop(index: number) {
    setTaskForm((current) => {
      const nextStops = current.stops.filter((_, stopIndex) => stopIndex !== index);
      return {
        ...current,
        stops: nextStops.length ? nextStops : [initialStop()],
      };
    });
  }

  async function submitArrangement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!arrangingGroup) {
      return;
    }

    setSubmitError("");
    const origin = parseCoordinates(taskForm.starting_point_coordinates);
    if (!origin) {
      setSubmitError("Starting point coordinates must be entered as latitude, longitude.");
      return;
    }

    const ending = parseCoordinates(taskForm.ending.coordinates);
    if (!ending || !taskForm.ending.township.trim()) {
      setSubmitError("Ending point township and coordinates are required.");
      return;
    }

    const routePoints = taskForm.stops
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

    if (!taskForm.vehicle_id || !taskForm.driver_id) {
      setSubmitError("Select both vehicle and driver before arranging the request group.");
      return;
    }

    setIsSubmitting(true);
    try {
      const requestIds = arrangingGroup.items.map((request) => request.id);
      await api.post("/api/vehicle-requests/assign-task", {
        request_ids: requestIds,
        admin_note: adminNote.trim() || null,
        task: {
          title: taskForm.title,
          description: taskForm.description || null,
          origin_name: taskForm.starting_point_name,
          origin_address: taskForm.starting_point_address || null,
          origin_latitude: origin.latitude,
          origin_longitude: origin.longitude,
          destination_name: taskForm.ending.township,
          destination_address: taskForm.ending.address || null,
          destination_latitude: ending.latitude,
          destination_longitude: ending.longitude,
          geofence_id: taskForm.ending.geofence_id || null,
          scheduled_at: taskForm.scheduled_at || null,
          vehicle_id: taskForm.vehicle_id,
          driver_id: taskForm.driver_id,
          estimated_distance_km: null,
          stops: routePoints,
        },
      });
      setSelectedIds((current) => {
        const next = new Set(current);
        requestIds.forEach((id) => next.delete(id));
        return next;
      });
      setTaskForm(initialTaskForm);
      setArrangingGroup(null);
      setAdminNote("");
      setMessage("Request group arranged as one driver task.");
      await load();
    } catch (error: any) {
      const networkErrorMessage =
        "Request arrangement failed before the browser could read the server response. Check the backend console and confirm database migrations are applied.";
      setSubmitError(error?.response?.data?.detail || (error?.message === "Network Error" ? networkErrorMessage : "Request arrangement failed. Check vehicle, driver, geofence, and coordinates."));
    } finally {
      setIsSubmitting(false);
    }
  }

  if (arrangingGroup) {
    return (
      <div className="stack management-page">
        <div className="task-form-shell">
          <TripFormComponent
            form={taskForm}
            vehicles={vehicles}
            drivers={drivers}
            geofences={geofences}
            townshipOptions={townshipOptions as string[]}
            isSubmitting={isSubmitting}
            submitError={submitError}
            onSubmit={submitArrangement}
            onFormChange={setTaskForm}
            onAddStop={addStop}
            onRemoveStop={removeStop}
            submitLabel={`Arrange ${arrangingGroup.items.length} request${arrangingGroup.items.length > 1 ? "s" : ""}`}
            showCancel={true}
            onCancelEdit={() => {
              setArrangingGroup(null);
              setTaskForm(initialTaskForm);
              setAdminNote("");
              setSubmitError("");
            }}
          />
        </div>
        <section className="panel task-form-shell">
          <label className="field">
            <span>Admin note</span>
            <input value={adminNote} onChange={(event) => setAdminNote(event.target.value)} placeholder="Optional note for requestors or internal tracking" />
          </label>
        </section>
      </div>
    );
  }

  return (
    <div className="stack management-page">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Request Queue</p>
            <h2>Submitted request forms</h2>
            <p>Click a request to arrange it individually, or select two or more requests to arrange one shared task.</p>
          </div>
          {selectedRequests.length >= 2 ? (
            <button type="button" onClick={() => openArrangement(selectedRequests)}>
              Arrange {selectedRequests.length} selected
            </button>
          ) : null}
        </div>
        {message ? <p className="helper-text">{message}</p> : null}
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th className="checkbox-cell">
                  <input
                    type="checkbox"
                    checked={pendingRequests.length > 0 && pendingRequests.every((request) => selectedIds.has(request.id))}
                    onChange={toggleAllPending}
                    aria-label="Select all pending requests"
                  />
                </th>
                <th>Requestor</th>
                <th>Employee</th>
                <th>Department</th>
                <th>Route</th>
                <th>Departure</th>
                <th>Arrival</th>
                <th>Passengers</th>
                <th>Vehicle type</th>
              </tr>
            </thead>
            <tbody>
              {pendingRequests.map((request) => (
                <tr className="click-row" key={request.id} onClick={() => openArrangement([request])}>
                  <td className="checkbox-cell" onClick={(event) => event.stopPropagation()}>
                    <input type="checkbox" checked={selectedIds.has(request.id)} onChange={() => toggleRequest(request.id)} aria-label={`Select request ${request.id}`} />
                  </td>
                  <td>{request.requester_name ?? request.requestor_name ?? request.requestor_email ?? "Requestor"}</td>
                  <td>{request.employee_id ?? "-"}</td>
                  <td>{request.department ?? "-"}</td>
                  <td>{routeLabel(request)}</td>
                  <td>{formatVmsDateTime(request.requested_at)}</td>
                  <td>{formatVmsDateTime(request.arrival_at)}</td>
                  <td>{request.passenger_count}</td>
                  <td>{request.requested_vehicle_type ?? "Any vehicle"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!pendingRequests.length ? <p className="helper-text">No pending vehicle requests right now.</p> : null}
        </div>
      </section>
    </div>
  );
}
