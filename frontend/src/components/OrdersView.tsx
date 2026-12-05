"use client";

import { FormEvent, useState } from "react";
import { apiFetch, ApiError, downloadCsv, formatMoney } from "@/lib/api";
import { Order } from "@/lib/types";

interface OrdersViewProps {
  orders: Order[];
  query: string;
  onRefresh: () => Promise<void>;
}

const ORDER_STATUSES = ["Pending", "Processing", "Shipped", "Delivered"];

export function OrdersView({ orders, query, onRefresh }: OrdersViewProps) {
  const [showAdd, setShowAdd] = useState(false);
  const [editing, setEditing] = useState<Order | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    customer: "",
    date: new Date().toLocaleDateString("en-US", {
      month: "short",
      day: "2-digit",
      year: "numeric",
    }),
    items: 1,
    amount: 0,
    status: "Processing",
  });

  const q = query.trim().toLowerCase();
  const filtered = orders.filter(
    (item) =>
      !q ||
      item.id.toLowerCase().includes(q) ||
      item.customer.toLowerCase().includes(q)
  );

  function openAdd() {
    setEditing(null);
    setForm({
      customer: "",
      date: new Date().toLocaleDateString("en-US", {
        month: "short",
        day: "2-digit",
        year: "numeric",
      }),
      items: 1,
      amount: 0,
      status: "Processing",
    });
    setError(null);
    setShowAdd(true);
  }

  function openEdit(item: Order) {
    setShowAdd(false);
    setEditing(item);
    setForm({
      customer: item.customer,
      date: item.date,
      items: item.items,
      amount: item.amount,
      status: item.status,
    });
    setError(null);
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      if (editing) {
        await apiFetch(`/api/orders/${encodeURIComponent(editing.id)}`, {
          method: "PUT",
          body: JSON.stringify(form),
        });
        setEditing(null);
      } else {
        await apiFetch("/api/orders", {
          method: "POST",
          body: JSON.stringify(form),
        });
        setShowAdd(false);
      }
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save order.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(item: Order) {
    if (!window.confirm(`Delete sales order ${item.id}?`)) return;
    setError(null);
    try {
      await apiFetch(`/api/orders/${encodeURIComponent(item.id)}`, {
        method: "DELETE",
      });
      if (editing?.id === item.id) setEditing(null);
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete order.");
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Sales &amp; Orders</h1>
          <p className="text-sm text-slate-500">Create and manage customer orders</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() =>
              downloadCsv(
                filtered as unknown as Record<string, unknown>[],
                "sales-orders.csv"
              )
            }
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            Export CSV
          </button>
          <button
            type="button"
            onClick={openAdd}
            className="rounded-lg bg-cyan-700 px-3.5 py-2 text-sm font-semibold text-white hover:bg-cyan-800 cursor-pointer"
          >
            + New Order
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {(showAdd || editing) && (
        <form
          onSubmit={handleSave}
          className="rounded-2xl glass-panel ring-1 ring-cyan-300/70 p-5 shadow-sm space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              {editing ? `Edit Order: ${editing.id}` : "New Sales Order"}
            </h2>
            <button
              type="button"
              onClick={() => {
                setShowAdd(false);
                setEditing(null);
              }}
              className="text-xs font-medium text-slate-500 hover:text-slate-800 cursor-pointer"
            >
              Cancel
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <input
              type="text"
              required
              placeholder="Customer name"
              value={form.customer}
              onChange={(e) => setForm({ ...form, customer: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="Date (e.g. Nov 18, 2026)"
              value={form.date}
              onChange={(e) => setForm({ ...form, date: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <label className="text-xs text-slate-600">
              Items
              <input
                type="number"
                min={1}
                value={form.items}
                onChange={(e) => setForm({ ...form, items: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs text-slate-600">
              Amount (₹)
              <input
                type="number"
                min={0}
                step="100"
                value={form.amount}
                onChange={(e) => setForm({ ...form, amount: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs text-slate-600">
              Status
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              >
                {Array.from(new Set([...ORDER_STATUSES, form.status])).map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-800 disabled:opacity-60 cursor-pointer"
            >
              {saving ? "Saving..." : editing ? "Save Changes" : "Save Order"}
            </button>
          </div>
        </form>
      )}

      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Order</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Items</th>
                <th className="py-3 px-4">Amount</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/70">
                  <td className="py-3 px-4 font-mono text-xs font-semibold text-slate-900">
                    {item.id}
                  </td>
                  <td className="py-3 px-4 text-slate-800">{item.customer}</td>
                  <td className="py-3 px-4 text-slate-600">{item.date}</td>
                  <td className="py-3 px-4 text-slate-700">{item.items}</td>
                  <td className="py-3 px-4 font-medium text-slate-900">
                    {formatMoney(item.amount)}
                  </td>
                  <td className="py-3 px-4">
                    <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                      {item.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => openEdit(item)}
                      className="text-xs font-semibold text-cyan-600 hover:text-cyan-800 cursor-pointer"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item)}
                      className="text-xs font-semibold text-red-600 hover:text-red-800 cursor-pointer"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
