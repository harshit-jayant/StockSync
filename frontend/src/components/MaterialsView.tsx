"use client";

import { FormEvent, useState } from "react";
import { apiFetch, ApiError, formatMoney } from "@/lib/api";
import { Material } from "@/lib/types";

interface MaterialsViewProps {
  materials: Material[];
  suppliers: string[];
  query: string;
  readOnly: boolean;
  onRefresh: () => Promise<void>;
}

const UNITS = ["pcs", "roll", "litre", "kg", "meter"];

export function MaterialsView({
  materials,
  suppliers,
  query,
  readOnly,
  onRefresh,
}: MaterialsViewProps) {
  const [showAdd, setShowAdd] = useState(false);
  const [editing, setEditing] = useState<Material | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    name: "",
    sku: "",
    supplier: suppliers[0] || "A.B.S. Enterprises",
    unit: "pcs",
    stock: 0,
    cost: 0,
    reorder: 0,
  });

  const q = query.trim().toLowerCase();
  const filtered = materials.filter(
    (item) =>
      !q ||
      item.name.toLowerCase().includes(q) ||
      item.sku.toLowerCase().includes(q) ||
      (item.supplier || "").toLowerCase().includes(q)
  );

  function openAdd() {
    setEditing(null);
    setForm({
      name: "",
      sku: "",
      supplier: suppliers[0] || "A.B.S. Enterprises",
      unit: "pcs",
      stock: 0,
      cost: 0,
      reorder: 0,
    });
    setError(null);
    setShowAdd(true);
  }

  function openEdit(item: Material) {
    setShowAdd(false);
    setEditing(item);
    setForm({
      name: item.name,
      sku: item.sku,
      supplier: item.supplier || suppliers[0] || "A.B.S. Enterprises",
      unit: item.unit,
      stock: item.stock,
      cost: Number(item.cost ?? 0),
      reorder: item.reorder,
    });
    setError(null);
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      if (editing) {
        await apiFetch(`/api/materials/${editing.id}`, {
          method: "PUT",
          body: JSON.stringify(form),
        });
        setEditing(null);
      } else {
        await apiFetch("/api/materials", {
          method: "POST",
          body: JSON.stringify(form),
        });
        setShowAdd(false);
      }
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save material.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(item: Material) {
    if (!window.confirm(`Delete ${item.name} (${item.sku})?`)) return;
    setError(null);
    try {
      await apiFetch(`/api/materials/${item.id}`, { method: "DELETE" });
      if (editing?.id === item.id) setEditing(null);
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete material.");
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Raw Materials</h1>
          <p className="text-sm text-slate-500">
            {readOnly
              ? "View component stock"
              : "Manage components and material inventory"}
          </p>
        </div>

        {!readOnly && (
          <button
            type="button"
            onClick={openAdd}
            className="rounded-lg bg-cyan-700 px-3.5 py-2 text-sm font-semibold text-white hover:bg-cyan-800 cursor-pointer"
          >
            + Add Material
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {(showAdd || editing) && !readOnly && (
        <form
          onSubmit={handleSave}
          className="rounded-2xl glass-panel ring-1 ring-cyan-300/70 p-5 shadow-sm space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              {editing ? `Edit: ${editing.name}` : "Add Raw Material"}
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

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <input
              type="text"
              required
              placeholder="Material name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="SKU"
              value={form.sku}
              onChange={(e) => setForm({ ...form, sku: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={form.supplier}
              onChange={(e) => setForm({ ...form, supplier: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {Array.from(new Set([...suppliers, form.supplier].filter(Boolean))).map(
                (sup) => (
                  <option key={sup} value={sup}>
                    {sup}
                  </option>
                )
              )}
            </select>
            <select
              value={form.unit}
              onChange={(e) => setForm({ ...form, unit: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {Array.from(new Set([...UNITS, form.unit])).map((u) => (
                <option key={u} value={u}>
                  {u}
                </option>
              ))}
            </select>
            <label className="text-xs text-slate-600">
              Stock
              <input
                type="number"
                min={0}
                value={form.stock}
                onChange={(e) => setForm({ ...form, stock: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs text-slate-600">
              Unit Cost (₹)
              <input
                type="number"
                min={0}
                step="0.01"
                value={form.cost}
                onChange={(e) => setForm({ ...form, cost: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs text-slate-600">
              Reorder Level
              <input
                type="number"
                min={0}
                value={form.reorder}
                onChange={(e) => setForm({ ...form, reorder: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-800 disabled:opacity-60 cursor-pointer"
            >
              {saving ? "Saving..." : editing ? "Save Changes" : "Save Material"}
            </button>
          </div>
        </form>
      )}

      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Material</th>
                <th className="py-3 px-4">SKU</th>
                {!readOnly && <th className="py-3 px-4">Supplier</th>}
                <th className="py-3 px-4">Stock</th>
                {!readOnly && <th className="py-3 px-4">Unit Cost</th>}
                <th className="py-3 px-4">Status</th>
                {!readOnly && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((item) => {
                const isLow = item.stock <= item.reorder;
                return (
                  <tr key={item.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4 font-medium text-slate-900">{item.name}</td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-600">{item.sku}</td>
                    {!readOnly && (
                      <td className="py-3 px-4 text-slate-600">{item.supplier}</td>
                    )}
                    <td className="py-3 px-4 font-semibold text-slate-900">
                      {item.stock} {item.unit}
                    </td>
                    {!readOnly && (
                      <td className="py-3 px-4 text-slate-800">{formatMoney(item.cost)}</td>
                    )}
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          isLow
                            ? "bg-amber-100 text-amber-800"
                            : "bg-emerald-100 text-emerald-800"
                        }`}
                      >
                        {isLow ? "Low Stock" : "In Stock"}
                      </span>
                    </td>
                    {!readOnly && (
                      <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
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
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
