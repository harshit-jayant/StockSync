"use client";

import { FormEvent, useState } from "react";
import { apiFetch, ApiError, downloadCsv, formatMoney } from "@/lib/api";
import { Product } from "@/lib/types";

interface ProductsViewProps {
  products: Product[];
  categories: string[];
  query: string;
  readOnly: boolean;
  onRefresh: () => Promise<void>;
}

export function ProductsView({
  products,
  categories,
  query,
  readOnly,
  onRefresh,
}: ProductsViewProps) {
  const [statusFilter, setStatusFilter] = useState("All");
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    name: "",
    sku: "",
    category: categories[0] || "",
    packing: "25/100",
    price: 0,
    cost: 0,
    stock: 0,
    min: 0,
  });

  const q = query.trim().toLowerCase();
  const filtered = products.filter((item) => {
    const matchesQuery =
      !q ||
      item.name.toLowerCase().includes(q) ||
      item.sku.toLowerCase().includes(q) ||
      item.category.toLowerCase().includes(q);
    const matchesStatus = statusFilter === "All" || item.status === statusFilter;
    return matchesQuery && matchesStatus;
  });

  function openAdd() {
    setEditingProduct(null);
    setForm({
      name: "",
      sku: "",
      category: categories[0] || "",
      packing: "25/100",
      price: 0,
      cost: 0,
      stock: 0,
      min: 0,
    });
    setError(null);
    setShowAdd(true);
  }

  function openEdit(item: Product) {
    setShowAdd(false);
    setEditingProduct(item);
    setForm({
      name: item.name,
      sku: item.sku,
      category: item.category,
      packing: item.packing,
      price: Number(item.price ?? 0),
      cost: Number(item.cost ?? 0),
      stock: item.stock,
      min: item.min,
    });
    setError(null);
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      if (editingProduct) {
        await apiFetch(`/api/products/${editingProduct.id}`, {
          method: "PUT",
          body: JSON.stringify(form),
        });
        setEditingProduct(null);
      } else {
        await apiFetch("/api/products", {
          method: "POST",
          body: JSON.stringify(form),
        });
        setShowAdd(false);
      }
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(item: Product) {
    if (!window.confirm(`Delete ${item.name} (${item.sku})? This cannot be undone.`)) {
      return;
    }
    setError(null);
    try {
      await apiFetch(`/api/products/${item.id}`, { method: "DELETE" });
      if (editingProduct?.id === item.id) {
        setEditingProduct(null);
      }
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete product.");
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {readOnly ? "Inventory" : "Finished Products"}
          </h1>
          <p className="text-sm text-slate-500">{products.length} capacitor models</p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
          >
            <option value="All">All statuses</option>
            <option value="In Stock">In Stock</option>
            <option value="Low Stock">Low Stock</option>
          </select>

          {!readOnly && (
            <>
              <button
                type="button"
                onClick={() =>
                  downloadCsv(
                    filtered as unknown as Record<string, unknown>[],
                    "products.csv"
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
                + Add Product
              </button>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {(showAdd || editingProduct) && !readOnly && (
        <form
          onSubmit={handleSave}
          className="rounded-2xl glass-panel ring-1 ring-cyan-300/70 p-5 shadow-sm space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              {editingProduct ? `Edit: ${editingProduct.name}` : "Add New Product"}
            </h2>
            <button
              type="button"
              onClick={() => {
                setShowAdd(false);
                setEditingProduct(null);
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
              placeholder="Product name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="Item code (SKU)"
              value={form.sku}
              onChange={(e) => setForm({ ...form, sku: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {Array.from(new Set([...categories, form.category].filter(Boolean))).map(
                (cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                )
              )}
            </select>
            <input
              type="text"
              placeholder="Packing (e.g. 25/100)"
              value={form.packing}
              onChange={(e) => setForm({ ...form, packing: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <label className="text-xs text-slate-600">
              Rate (₹)
              <input
                type="number"
                min={0}
                step="0.01"
                value={form.price}
                onChange={(e) => setForm({ ...form, price: Number(e.target.value) })}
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
              Stock
              <input
                type="number"
                min={0}
                step={1}
                value={form.stock}
                onChange={(e) => setForm({ ...form, stock: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs text-slate-600">
              Reorder Level
              <input
                type="number"
                min={0}
                step={1}
                value={form.min}
                onChange={(e) => setForm({ ...form, min: Number(e.target.value) })}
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
              {saving ? "Saving..." : editingProduct ? "Save Changes" : "Save Product"}
            </button>
          </div>
        </form>
      )}

      <div className="rounded-2xl glass-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Finished Product</th>
                <th className="py-3 px-4">Item Code</th>
                <th className="py-3 px-4">Application</th>
                {!readOnly && <th className="py-3 px-4">Rate</th>}
                {!readOnly && <th className="py-3 px-4">Unit Cost</th>}
                <th className="py-3 px-4">Packing</th>
                <th className="py-3 px-4">Stock</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/70">
                  <td className="py-3 px-4 font-medium text-slate-900">{item.name}</td>
                  <td className="py-3 px-4 font-mono text-xs text-slate-600">{item.sku}</td>
                  <td className="py-3 px-4 text-slate-600">{item.category}</td>
                  {!readOnly && (
                    <td className="py-3 px-4 text-slate-800">{formatMoney(item.price)}</td>
                  )}
                  {!readOnly && (
                    <td className="py-3 px-4 text-slate-600">{formatMoney(item.cost)}</td>
                  )}
                  <td className="py-3 px-4 text-slate-600">{item.packing}</td>
                  <td className="py-3 px-4 font-semibold text-slate-900">{item.stock}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        item.status === "Low Stock"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {item.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                    {readOnly ? (
                      <button
                        type="button"
                        onClick={() => setSelectedProduct(item)}
                        className="text-xs font-semibold text-cyan-600 hover:text-cyan-800 cursor-pointer"
                      >
                        Details
                      </button>
                    ) : (
                      <>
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
                      </>
                    )}
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={readOnly ? 7 : 9} className="py-8 text-center text-slate-500">
                    No products match your filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {readOnly && selectedProduct && (
        <div className="rounded-2xl glass-panel p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-base font-semibold text-slate-900">
              {selectedProduct.name}
            </h3>
            <button
              type="button"
              onClick={() => setSelectedProduct(null)}
              className="text-xs text-slate-500 hover:text-slate-800 cursor-pointer"
            >
              Close
            </button>
          </div>
          <dl className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Part Number</dt>
              <dd className="font-mono font-medium text-slate-900">{selectedProduct.sku}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Category</dt>
              <dd className="font-medium text-slate-900">{selectedProduct.category}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Packing</dt>
              <dd className="font-medium text-slate-900">{selectedProduct.packing}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Available Stock</dt>
              <dd className="font-medium text-slate-900">
                {selectedProduct.stock} ({selectedProduct.status})
              </dd>
            </div>
          </dl>
        </div>
      )}
    </div>
  );
}
