"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { apiFetch, ApiError } from "@/lib/api";
import { AuditLogItem, StockHistoryItem, User } from "@/lib/types";

export function EmployeeManagementView({ currentUser }: { currentUser: User }) {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tempCreds, setTempCreds] = useState<{
    email: string;
    password: string;
  } | null>(null);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [creating, setCreating] = useState(false);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<{ users: User[] }>("/api/admin/employees");
      setUsers(res.users);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setTempCreds(null);
    setCreating(true);
    try {
      const res = await apiFetch<{ user: User; temporary_password: string }>(
        "/api/admin/employees",
        {
          method: "POST",
          body: JSON.stringify({ full_name: fullName, email }),
        }
      );
      setTempCreds({
        email: res.user.email,
        password: res.temporary_password,
      });
      setFullName("");
      setEmail("");
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create employee.");
    } finally {
      setCreating(false);
    }
  }

  async function handleToggleActive(target: User) {
    setError(null);
    try {
      await apiFetch(`/api/admin/employees/${target.id}/active`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !target.is_active }),
      });
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update status.");
    }
  }

  async function handleResetPassword(target: User) {
    setError(null);
    setTempCreds(null);
    try {
      const res = await apiFetch<{ user: User; temporary_password: string }>(
        `/api/admin/employees/${target.id}/reset-password`,
        { method: "POST" }
      );
      setTempCreds({
        email: res.user.email,
        password: res.temporary_password,
      });
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to reset password.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Employee Management</h1>
        <p className="text-sm text-slate-500">
          Create employee accounts, issue temporary passwords, and manage access
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {tempCreds && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-semibold">
            Temporary password generated for {tempCreds.email} (shown once):
          </p>
          <p className="mt-1 font-mono text-base font-bold select-all">
            {tempCreds.password}
          </p>
          <p className="mt-1 text-xs text-amber-800">
            The employee will be required to change this password on first sign-in.
          </p>
        </div>
      )}

      <form
        onSubmit={handleCreate}
        className="rounded-2xl glass-panel p-5 space-y-4"
      >
        <h2 className="text-base font-semibold text-slate-900">Add Employee Account</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="text"
            required
            placeholder="Full name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="email"
            required
            placeholder="Email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={creating}
            className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-800 disabled:opacity-60 cursor-pointer"
          >
            {creating ? "Creating..." : "Create Employee"}
          </button>
        </div>
      </form>

      <div className="rounded-2xl glass-panel overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading accounts...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Email</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-3 px-4 font-medium text-slate-900">{u.full_name}</td>
                    <td className="py-3 px-4 text-slate-600">{u.email}</td>
                    <td className="py-3 px-4 uppercase text-xs font-semibold text-slate-700">
                      {u.role}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          u.is_active
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {u.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right space-x-3 whitespace-nowrap">
                      {u.id !== currentUser.id && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleResetPassword(u)}
                            className="text-xs font-semibold text-cyan-600 hover:text-cyan-800 cursor-pointer"
                          >
                            Reset Password
                          </button>
                          <button
                            type="button"
                            onClick={() => handleToggleActive(u)}
                            className="text-xs font-semibold text-slate-700 hover:text-slate-900 cursor-pointer"
                          >
                            {u.is_active ? "Deactivate" : "Activate"}
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export function AuditLogsView() {
  const [items, setItems] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: AuditLogItem[] }>("/api/admin/audit-logs")
      .then((res) => setItems(res.items))
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load audit logs.")
      )
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Audit Logs</h1>
        <p className="text-sm text-slate-500">
          Security, account, and inventory mutation history
        </p>
      </div>
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="rounded-2xl glass-panel overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading audit logs...</div>
        ) : items.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">No audit events recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-4">Actor</th>
                  <th className="py-3 px-4">Action</th>
                  <th className="py-3 px-4">Target</th>
                  <th className="py-3 px-4">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((item, idx) => (
                  <tr key={item.id ?? `${item.created_at}-${item.action}-${idx}`}>
                    <td className="py-2.5 px-4 text-xs text-slate-500 whitespace-nowrap">
                      {item.created_at}
                    </td>
                    <td className="py-2.5 px-4 text-slate-700">
                      {item.actor_email || item.actor_id || "system"}
                    </td>
                    <td className="py-2.5 px-4 font-mono text-xs text-slate-900">
                      {item.action}
                    </td>
                    <td className="py-2.5 px-4 text-slate-600">
                      {item.affected_type} #{item.affected_id}
                    </td>
                    <td className="py-2.5 px-4 font-mono text-xs text-slate-500 max-w-md truncate">
                      {JSON.stringify(item.details)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export function StockHistoryView() {
  const [items, setItems] = useState<StockHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: StockHistoryItem[] }>("/api/stock-history")
      .then((res) => setItems(res.items))
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load stock history.")
      )
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Stock History</h1>
        <p className="text-sm text-slate-500">
          Recent saved changes to product and material quantities
        </p>
      </div>
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="rounded-2xl glass-panel overflow-hidden">
        {loading ? (
          <div className="p-6 text-sm text-slate-500">Loading stock history...</div>
        ) : items.length === 0 ? (
          <div className="p-6 text-sm text-slate-500">
            No stock quantity changes have been recorded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4">Record Type</th>
                  <th className="py-3 px-4">Record ID</th>
                  <th className="py-3 px-4">Previous Qty</th>
                  <th className="py-3 px-4">New Qty</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((item, idx) => (
                  <tr key={item.id ?? `${item.created_at}-${item.affected_type}-${item.affected_id}-${idx}`}>
                    <td className="py-2.5 px-4 text-xs text-slate-500 whitespace-nowrap">
                      {item.created_at}
                    </td>
                    <td className="py-2.5 px-4 capitalize text-slate-800">
                      {item.affected_type}
                    </td>
                    <td className="py-2.5 px-4 font-mono text-xs text-slate-600">
                      {item.affected_id}
                    </td>
                    <td className="py-2.5 px-4 text-slate-600">
                      {String(item.details?.before ?? "—")}
                    </td>
                    <td className="py-2.5 px-4 font-semibold text-slate-900">
                      {String(item.details?.after ?? "—")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
