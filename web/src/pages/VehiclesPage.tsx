import { FormEvent, useCallback, useEffect, useState } from "react";

import api from "../api/client";
import { usePageToolbar } from "../context/PageToolbarContext";
import type { MasterVehicle } from "../types";

const initialForm = {
  name: "",
  ownership: "ownship",
  vehicle_category: "car",
  plate_number: "",
  current_kilo: 0,
  fuel_type: "petrol",
  brand: "",
  model: "",
  manufacture_year: "",
  color: ""
};

export function VehiclesPage() {
  const [vehicles, setVehicles] = useState<MasterVehicle[]>([]);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  async function load() {
    const response = await api.get("/api/master/vehicles");
    setVehicles(response.data);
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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = {
      ...form,
      manufacture_year: form.manufacture_year ? Number(form.manufacture_year) : null
    };
    if (editingId) {
      await api.put(`/api/master/vehicles/${editingId}`, { ...payload, is_active: vehicles.find((item) => item.id == editingId)?.is_active ?? true });
    } else {
      await api.post("/api/master/vehicles", payload);
    }
    setForm(initialForm);
    setEditingId(null);
    setShowForm(false);
    await load();
  }

  function startEdit(vehicle: MasterVehicle) {
    setEditingId(vehicle.id);
    setShowForm(true);
    setForm({
      name: vehicle.name,
      ownership: vehicle.ownership,
      vehicle_category: vehicle.vehicle_category ?? "car",
      plate_number: vehicle.plate_number,
      current_kilo: vehicle.current_kilo,
      fuel_type: vehicle.fuel_type ?? "petrol",
      brand: vehicle.brand ?? "",
      model: vehicle.model ?? "",
      manufacture_year: vehicle.manufacture_year?.toString() ?? "",
      color: vehicle.color ?? "",
    });
  }

  async function toggleActive(vehicle: MasterVehicle) {
    await api.put(`/api/master/vehicles/${vehicle.id}`, {
      name: vehicle.name,
      ownership: vehicle.ownership,
      vehicle_category: vehicle.vehicle_category ?? "car",
      plate_number: vehicle.plate_number,
      current_kilo: vehicle.current_kilo,
      fuel_type: vehicle.fuel_type ?? "petrol",
      brand: vehicle.brand,
      model: vehicle.model,
      manufacture_year: vehicle.manufacture_year,
      color: vehicle.color,
      is_active: !vehicle.is_active,
    });
    await load();
  }

  async function deleteVehicle(vehicleId: number) {
    await api.delete(`/api/master/vehicles/${vehicleId}`);
    if (editingId === vehicleId) {
      setEditingId(null);
      setForm(initialForm);
    }
    await load();
  }

  const filteredVehicles = vehicles.filter((vehicle) =>
    [vehicle.name, vehicle.plate_number, vehicle.brand ?? "", vehicle.model ?? "", vehicle.vehicle_category ?? ""]
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="stack management-page">
      {showForm ? (
      <section className="panel panel-narrow">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Master Data</p>
            <h2>{editingId ? "Edit Vehicle" : "New Vehicle"}</h2>
          </div>
        </div>
        <form className="form-grid compact-form-grid" onSubmit={handleSubmit}>
          <label className="field">
            <span>Vehicle Name</span>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder='e.g. "My Car", "Truck 1"' />
          </label>
          <label className="field">
            <span>Ownership</span>
            <select value={form.ownership} onChange={(e) => setForm({ ...form, ownership: e.target.value })}>
              <option value="ownship">Ownship</option>
              <option value="external">External</option>
            </select>
          </label>
          <label className="field">
            <span>Vehicle Type</span>
            <select value={form.vehicle_category} onChange={(e) => setForm({ ...form, vehicle_category: e.target.value })}>
              <option value="car">Car</option>
              <option value="bike">Bike</option>
              <option value="truck">Truck</option>
              <option value="bus">Bus</option>
            </select>
          </label>
          <label className="field">
            <span>Plate Number</span>
            <input value={form.plate_number} onChange={(e) => setForm({ ...form, plate_number: e.target.value })} />
          </label>
          <label className="field">
            <span>Current Kilometer / Odometer</span>
            <input type="number" value={form.current_kilo} onChange={(e) => setForm({ ...form, current_kilo: Number(e.target.value) })} />
          </label>
          <label className="field">
            <span>Fuel Type</span>
            <select value={form.fuel_type} onChange={(e) => setForm({ ...form, fuel_type: e.target.value })}>
              <option value="petrol">Petrol</option>
              <option value="diesel">Diesel</option>
              <option value="electric">Electric</option>
            </select>
          </label>
          <label className="field">
            <span>Brand</span>
            <input value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} placeholder="Toyota, Honda" />
          </label>
          <label className="field">
            <span>Model</span>
            <input value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })} placeholder="Corolla, Civic" />
          </label>
          <label className="field">
            <span>Year of Manufacture</span>
            <input type="number" value={form.manufacture_year} onChange={(e) => setForm({ ...form, manufacture_year: e.target.value })} />
          </label>
          <label className="field">
            <span>Color</span>
            <input value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
          </label>
          <div className="field action-field field-span-2">
            <span>Action</span>
            <div className="inline-actions">
              <button type="submit">{editingId ? "Update vehicle" : "Add vehicle"}</button>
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
            <h2>Vehicle List</h2>
          </div>
        </div>
        <div className="table-toolbar">
          <label className="field">
            <span>Search</span>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search vehicle, plate, brand, model" />
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Vehicle Name</th>
                <th>Ownership</th>
                <th>Type</th>
                <th>Plate Number</th>
                <th>Brand</th>
                <th>Model</th>
                <th>Year</th>
                <th>Fuel</th>
                <th>Color</th>
                <th>Odometer</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredVehicles.map((vehicle) => (
                <tr key={vehicle.id}>
                  <td>{vehicle.name}</td>
                  <td>{vehicle.ownership}</td>
                  <td>{vehicle.vehicle_category ?? "-"}</td>
                  <td>{vehicle.plate_number}</td>
                  <td>{vehicle.brand ?? "-"}</td>
                  <td>{vehicle.model ?? "-"}</td>
                  <td>{vehicle.manufacture_year ?? "-"}</td>
                  <td>{vehicle.fuel_type ?? "-"}</td>
                  <td>{vehicle.color ?? "-"}</td>
                  <td>{vehicle.current_kilo}</td>
                  <td>{vehicle.is_active ? "Active" : "Inactive"}</td>
                  <td>
                    <div className="inline-actions">
                      <button type="button" className="ghost-button" onClick={() => startEdit(vehicle)}>Edit</button>
                      <button type="button" className="ghost-button" onClick={() => toggleActive(vehicle)}>
                        {vehicle.is_active ? "Inactive" : "Active"}
                      </button>
                      <button type="button" className="ghost-button" onClick={() => void deleteVehicle(vehicle.id)}>Delete</button>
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
