import { FormEvent, useCallback, useEffect, useState } from "react";

import api from "../api/client";
import { usePageToolbar } from "../context/PageToolbarContext";
import type { MasterDriver } from "../types";

const initialForm = {
  full_name: "",
  driver_type: "staff",
  phone_number: "",
  license_number: ""
};

export function DriversPage() {
  const [drivers, setDrivers] = useState<MasterDriver[]>([]);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  async function load() {
    const response = await api.get("/api/master/drivers");
    setDrivers(response.data);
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
    if (editingId) {
      await api.put(`/api/master/drivers/${editingId}`, {
        ...form,
        is_active: drivers.find((item) => item.id === editingId)?.is_active ?? true,
      });
    } else {
      await api.post("/api/master/drivers", form);
    }
    setForm(initialForm);
    setEditingId(null);
    setShowForm(false);
    await load();
  }

  function startEdit(driver: MasterDriver) {
    setEditingId(driver.id);
    setShowForm(true);
    setForm({
      full_name: driver.full_name,
      driver_type: driver.driver_type,
      phone_number: driver.phone_number ?? "",
      license_number: driver.license_number ?? "",
    });
  }

  async function toggleActive(driver: MasterDriver) {
    await api.put(`/api/master/drivers/${driver.id}`, {
      full_name: driver.full_name,
      driver_type: driver.driver_type,
      phone_number: driver.phone_number,
      license_number: driver.license_number,
      is_active: !driver.is_active,
    });
    await load();
  }

  async function deleteDriver(driverId: number) {
    await api.delete(`/api/master/drivers/${driverId}`);
    if (editingId === driverId) {
      setEditingId(null);
      setForm(initialForm);
    }
    await load();
  }

  const filteredDrivers = drivers.filter((driver) =>
    [driver.full_name, driver.phone_number ?? "", driver.license_number ?? "", driver.driver_type]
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
            <h2>{editingId ? "Edit Driver" : "New Driver"}</h2>
          </div>
        </div>
        <form className="form-grid compact-form-grid" onSubmit={handleSubmit}>
          <label className="field">
            <span>Driver Name</span>
            <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </label>
          <label className="field">
            <span>Driver Type</span>
            <select value={form.driver_type} onChange={(e) => setForm({ ...form, driver_type: e.target.value })}>
              <option value="staff">Staff</option>
              <option value="freelance">Freelance</option>
            </select>
          </label>
          <label className="field">
            <span>Phone Number</span>
            <input value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} />
          </label>
          <label className="field">
            <span>License Number</span>
            <input value={form.license_number} onChange={(e) => setForm({ ...form, license_number: e.target.value })} />
          </label>
          <div className="field action-field field-span-2">
            <span>Action</span>
            <div className="inline-actions">
              <button type="submit">{editingId ? "Update driver" : "Add driver"}</button>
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
            <h2>Driver List</h2>
          </div>
        </div>
        <div className="table-toolbar">
          <label className="field">
            <span>Search</span>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search driver, phone, license" />
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Type</th>
                <th>Phone</th>
                <th>License</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredDrivers.map((driver) => (
                <tr key={driver.id}>
                  <td>{driver.full_name}</td>
                  <td>{driver.driver_type}</td>
                  <td>{driver.phone_number || "-"}</td>
                  <td>{driver.license_number || "-"}</td>
                  <td>{driver.is_active ? "Active" : "Inactive"}</td>
                  <td>
                    <div className="inline-actions">
                      <button type="button" className="ghost-button" onClick={() => startEdit(driver)}>Edit</button>
                      <button type="button" className="ghost-button" onClick={() => void toggleActive(driver)}>
                        {driver.is_active ? "Inactive" : "Active"}
                      </button>
                      <button type="button" className="ghost-button" onClick={() => void deleteDriver(driver.id)}>Delete</button>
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
