import { FormEvent, useCallback, useEffect, useState } from "react";

import api from "../api/client";
import { usePageToolbar } from "../context/PageToolbarContext";
import type { LookupGeofence } from "../types";

const initialForm = {
  name: "",
  coordinates: "16.8661, 96.1951",
  township: "",
  address: "",
  radius_meters: 150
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

export function GeofencesPage() {
  const [geofences, setGeofences] = useState<LookupGeofence[]>([]);
  const [form, setForm] = useState(initialForm);
  const [resolvingTownship, setResolvingTownship] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  async function load() {
    const response = await api.get("/api/master/geofences");
    setGeofences(response.data);
  }

  useEffect(() => {
    void load();
  }, []);

  const openNew = useCallback(() => {
    setEditingId(null);
    setForm(initialForm);
    setShowForm(true);
  }, []);

  usePageToolbar({ label: "New", onClick: openNew });

  async function resolveTownship() {
    const parsed = parseCoordinates(form.coordinates);
    if (!parsed) return;
    setResolvingTownship(true);
    try {
      const response = await api.get("/api/master/geofences/resolve-township", {
        params: parsed
      });
      setForm((current) => ({ ...current, township: response.data.township ?? "" }));
    } catch (_) {
      // Leave township empty if lookup fails.
    } finally {
      setResolvingTownship(false);
    }
  }

  useEffect(() => {
    const parsed = parseCoordinates(form.coordinates);
    if (!parsed) {
      return undefined;
    }
    const timer = window.setTimeout(() => {
      void resolveTownship();
    }, 500);

    return () => window.clearTimeout(timer);
  }, [form.coordinates]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = parseCoordinates(form.coordinates);
    if (!parsed) {
      return;
    }
    const payload = {
      name: form.name,
      latitude: parsed.latitude,
      longitude: parsed.longitude,
      township: form.township || null,
      address: form.address || null,
      radius_meters: form.radius_meters
    };
    if (editingId) {
      await api.put(`/api/master/geofences/${editingId}`, {
        ...payload,
        is_active: geofences.find((item) => item.id === editingId)?.is_active ?? true,
      });
    } else {
      await api.post("/api/master/geofences", payload);
    }
    setForm(initialForm);
    setEditingId(null);
    setShowForm(false);
    await load();
  }

  function startEdit(geofence: LookupGeofence) {
    setEditingId(geofence.id);
    setShowForm(true);
    setForm({
      name: geofence.name,
      coordinates: `${geofence.latitude}, ${geofence.longitude}`,
      township: geofence.township ?? "",
      address: geofence.address ?? "",
      radius_meters: geofence.radius_meters,
    });
  }

  async function toggleActive(geofence: LookupGeofence) {
    await api.put(`/api/master/geofences/${geofence.id}`, {
      name: geofence.name,
      latitude: geofence.latitude,
      longitude: geofence.longitude,
      township: geofence.township,
      address: geofence.address,
      radius_meters: geofence.radius_meters,
      is_active: !(geofence.is_active ?? true),
    });
    await load();
  }

  async function deleteGeofence(geofenceId: number) {
    await api.delete(`/api/master/geofences/${geofenceId}`);
    if (editingId === geofenceId) {
      setEditingId(null);
      setForm(initialForm);
    }
    await load();
  }

  const filteredGeofences = geofences.filter((geofence) =>
    [geofence.name, geofence.township ?? "", geofence.address ?? ""].join(" ").toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="stack management-page">
      {showForm ? (
      <section className="panel panel-narrow">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Master Data</p>
            <h2>{editingId ? "Edit Geofence" : "New Geofence"}</h2>
          </div>
        </div>
        <form className="form-grid compact-form-grid" onSubmit={handleSubmit}>
          <label className="field">
            <span>Geofence Name</span>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </label>
          <label className="field">
            <span>Coordinates</span>
            <input
              value={form.coordinates}
              onChange={(e) => setForm({ ...form, coordinates: e.target.value })}
              placeholder="16.8795069826293, 96.13780546541321"
            />
          </label>
          <label className="field field-span-2">
            <span>Address</span>
            <input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
          </label>
          <label className="field">
            <span>Township</span>
            <input value={form.township} onChange={(e) => setForm({ ...form, township: e.target.value })} />
          </label>
          <label className="field">
            <span>Radius Meters</span>
            <input type="number" value={form.radius_meters} onChange={(e) => setForm({ ...form, radius_meters: Number(e.target.value) })} />
          </label>
          <div className="field action-field field-span-2">
            <span>Action</span>
            <div className="inline-actions">
              <button type="button" className="ghost-button" onClick={() => void resolveTownship()}>
                {resolvingTownship ? "Detecting..." : "Auto detect township"}
              </button>
              <button type="submit">{editingId ? "Update geofence" : "Add geofence"}</button>
              <button type="button" className="ghost-button" onClick={() => { setEditingId(null); setForm(initialForm); setShowForm(false); }}>
                Cancel
              </button>
            </div>
          </div>
        </form>
      </section>
      ) : null}

      {!showForm ? (
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Registry</p>
            <h2>Geofence List</h2>
          </div>
        </div>
        <div className="table-toolbar">
          <label className="field">
            <span>Search</span>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search geofence, township, address" />
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Township</th>
                <th>Address</th>
                <th>Latitude</th>
                <th>Longitude</th>
                <th>Radius</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredGeofences.map((geofence) => (
                <tr key={geofence.id}>
                  <td>{geofence.name}</td>
                  <td>{geofence.township || "-"}</td>
                  <td>{geofence.address || "-"}</td>
                  <td>{geofence.latitude}</td>
                  <td>{geofence.longitude}</td>
                  <td>{geofence.radius_meters}</td>
                  <td>{(geofence.is_active ?? true) ? "Active" : "Inactive"}</td>
                  <td>
                    <div className="inline-actions">
                      <button type="button" className="ghost-button" onClick={() => startEdit(geofence)}>Edit</button>
                      <button type="button" className="ghost-button" onClick={() => void toggleActive(geofence)}>
                        {(geofence.is_active ?? true) ? "Inactive" : "Active"}
                      </button>
                      <button type="button" className="ghost-button" onClick={() => void deleteGeofence(geofence.id)}>Delete</button>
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
