import { FormEvent, useCallback, useEffect, useState } from "react";

import api from "../api/client";
import { usePageToolbar } from "../context/PageToolbarContext";
import type { ManagedUser } from "../types";

const initialForm = {
  employee_id: "",
  full_name: "",
  department: "",
  email: "",
  password: "",
  role: "admin",
  is_active: true,
  driver_type: "staff",
  phone_number: "",
  license_number: "",
};

export function UsersPage() {
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");

  async function load() {
    const response = await api.get("/api/master/users");
    setUsers(response.data);
  }

  useEffect(() => {
    void load();
  }, []);

  const resetForm = useCallback(() => {
    setEditingId(null);
    setForm(initialForm);
    setShowForm(false);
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
      password: form.password || (editingId ? null : ""),
      driver_type: form.role === "driver" ? form.driver_type : null,
      phone_number: form.role === "driver" ? form.phone_number || null : null,
      license_number: form.role === "driver" ? form.license_number || null : null,
    };
    if (editingId) {
      await api.put(`/api/master/users/${editingId}`, payload);
    } else {
      await api.post("/api/master/users", payload);
    }
    resetForm();
    await load();
  }

  function startEdit(user: ManagedUser) {
    setEditingId(user.id);
    setShowForm(true);
    setForm({
      employee_id: user.employee_id ?? "",
      full_name: user.full_name,
      department: user.department ?? "",
      email: user.email,
      password: "",
      role: user.role,
      is_active: user.is_active,
      driver_type: user.driver_type ?? "staff",
      phone_number: user.phone_number ?? "",
      license_number: user.license_number ?? "",
    });
  }

  async function toggleActive(user: ManagedUser) {
    await api.put(`/api/master/users/${user.id}`, {
      full_name: user.full_name,
      employee_id: user.employee_id ?? "",
      department: user.department ?? "",
      email: user.email,
      password: null,
      role: user.role,
      is_active: !user.is_active,
      driver_type: user.driver_type,
      phone_number: user.phone_number,
      license_number: user.license_number,
    });
    await load();
  }

  async function deleteUser(userId: number) {
    await api.delete(`/api/master/users/${userId}`);
    if (editingId === userId) {
      resetForm();
    }
    await load();
  }

  const filteredUsers = users.filter((user) =>
    [
      user.full_name,
      user.employee_id ?? "",
      user.department ?? "",
      user.email,
      user.role,
      user.mapped_driver_name ?? "",
      user.driver_type ?? "",
      user.phone_number ?? "",
    ]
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
            <p className="eyebrow">Access Control</p>
            <h2>{editingId ? "Edit User" : "New User"}</h2>
          </div>
        </div>
        <form className="form-grid compact-form-grid" onSubmit={handleSubmit}>
                <label className="field">
                  <span>ID</span>
                  <input value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })} required />
                </label>
                <label className="field">
                  <span>Full Name</span>
                  <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>Department</span>
                  <input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
                </label>
                <label className="field">
                  <span>Email</span>
                  <input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                </label>
                <label className="field">
                  <span>Password</span>
                  <input
                    type="password"
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    placeholder={editingId ? "Leave blank to keep current password" : ""}
                  />
                </label>
                <label className="field">
                  <span>Access Mapping</span>
                  <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as "admin" | "driver" | "requestor" })}>
                    <option value="admin">Admin - Web access and full management</option>
                    <option value="driver">Driver - Mobile access only</option>
                    <option value="requestor">Requestor - Mobile vehicle requests</option>
                  </select>
                </label>
                {form.role === "driver" ? (
                  <>
                    <label className="field">
                      <span>Mapped Driver Type</span>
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
                    <label className="field">
                      <span>Status</span>
                      <select value={String(form.is_active)} onChange={(e) => setForm({ ...form, is_active: e.target.value === "true" })}>
                        <option value="true">Active</option>
                        <option value="false">Inactive</option>
                      </select>
                    </label>
                  </>
                ) : (
                  <label className="field">
                    <span>Status</span>
                    <select value={String(form.is_active)} onChange={(e) => setForm({ ...form, is_active: e.target.value === "true" })}>
                      <option value="true">Active</option>
                      <option value="false">Inactive</option>
                    </select>
                  </label>
                )}
                <div className="field action-field field-span-2">
                  <span>Action</span>
                  <div className="inline-actions">
                    <button type="submit">{editingId ? "Update user" : "Create user"}</button>
                    <button type="button" className="ghost-button" onClick={resetForm}>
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
            <h2>User List</h2>
          </div>
        </div>
        <div className="table-toolbar">
          <label className="field">
            <span>Search</span>
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search user, role, mapped driver" />
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>ID</th>
                <th>Department</th>
                <th>Email</th>
                <th>Role</th>
                <th>Mapped Driver</th>
                <th>Driver Type</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredUsers.map((user) => (
                <tr key={user.id}>
                  <td>{user.full_name}</td>
                  <td>{user.employee_id ?? "-"}</td>
                  <td>{user.department ?? "-"}</td>
                  <td>{user.email}</td>
                  <td>{user.role}</td>
                  <td>{user.role === "driver" ? user.mapped_driver_name ?? "Driver profile" : user.role === "requestor" ? "Requestor access" : "Admin access"}</td>
                  <td>{user.driver_type ?? "-"}</td>
                  <td>{user.is_active ? "Active" : "Inactive"}</td>
                  <td>
                    <div className="inline-actions">
                      <button type="button" className="ghost-button" onClick={() => startEdit(user)}>Edit</button>
                      <button type="button" className="ghost-button" onClick={() => void toggleActive(user)}>
                        {user.is_active ? "Inactive" : "Active"}
                      </button>
                      <button type="button" className="ghost-button" onClick={() => void deleteUser(user.id)}>Delete</button>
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
