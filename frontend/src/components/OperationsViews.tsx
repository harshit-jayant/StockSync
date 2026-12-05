"use client";

import { useState } from "react";
import { downloadCsv, formatMoney } from "@/lib/api";
import { BootstrapData } from "@/lib/types";

export function BomView({ data }: { data: BootstrapData }) {
  const [selectedId, setSelectedId] = useState<number>(data.products[0]?.id ?? 0);
  const selected = data.products.find((p) => p.id === selectedId) || data.products[0];
  const estimatedCost = data.materials.reduce((acc, m) => acc + Number(m.cost ?? 0), 0);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Bill of Materials</h1>
        <p className="text-sm text-slate-500">
          Components required for one finished capacitor unit
        </p>
      </div>

      {!selected ? (
        <p className="text-sm text-slate-500">Add a finished product to view BOM.</p>
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl glass-panel p-5">
            <div className="min-w-[260px]">
              <label className="block text-xs font-medium text-slate-500 mb-1">
                Finished Product
              </label>
              <select
                value={selected.id}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              >
                {data.products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <p className="text-xs font-medium text-slate-500">
                Estimated Manufacturing Cost
              </p>
              <p className="text-2xl font-bold text-slate-900">
                {formatMoney(estimatedCost)}
              </p>
            </div>
          </div>

          <div className="rounded-2xl glass-panel overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Component</th>
                  <th className="py-3 px-4">Quantity</th>
                  <th className="py-3 px-4">Unit Cost</th>
                  <th className="py-3 px-4">Total Cost</th>
                  <th className="py-3 px-4">Availability</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.materials.map((m) => {
                  const ok = m.stock >= m.reorder;
                  return (
                    <tr key={m.id}>
                      <td className="py-3 px-4 font-medium text-slate-900">{m.name}</td>
                      <td className="py-3 px-4 text-slate-600">1 {m.unit}</td>
                      <td className="py-3 px-4 text-slate-800">{formatMoney(m.cost)}</td>
                      <td className="py-3 px-4 text-slate-800">{formatMoney(m.cost)}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                            ok
                              ? "bg-emerald-100 text-emerald-800"
                              : "bg-red-100 text-red-800"
                          }`}
                        >
                          {ok ? "Available" : "Shortage"}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

export function ProductionView({ data }: { data: BootstrapData }) {
  const [selectedId, setSelectedId] = useState<number>(data.products[0]?.id ?? 0);
  const [quantity, setQuantity] = useState(25);
  const [startedMsg, setStartedMsg] = useState<string | null>(null);

  const selected = data.products.find((p) => p.id === selectedId) || data.products[0];
  const shortage = data.materials.some((m) => m.stock < quantity);
  const unitCost = data.materials.reduce((acc, m) => acc + Number(m.cost ?? 0), 0);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Production</h1>
        <p className="text-sm text-slate-500">
          Plan and track capacitor manufacturing orders
        </p>
      </div>

      {startedMsg && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {startedMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-2xl glass-panel p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Create Production Order</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <label className="text-xs text-slate-600">
              Finished Product
              <select
                value={selected?.id ?? 0}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              >
                {data.products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-slate-600">
              Production Quantity
              <input
                type="number"
                min={1}
                value={quantity}
                onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
              />
            </label>
          </div>

          <div className="pt-2 space-y-2">
            <h3 className="text-sm font-semibold text-slate-800">Required Components</h3>
            {data.materials.map((m) => {
              const ok = m.stock >= quantity;
              return (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded-lg bg-slate-50 px-3.5 py-2 text-sm"
                >
                  <span className="text-slate-800">
                    {m.name} — {quantity} {m.unit}
                  </span>
                  <span
                    className={`font-semibold ${ok ? "text-emerald-700" : "text-red-600"}`}
                  >
                    {ok ? "Available" : "Short"}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="rounded-2xl glass-panel p-5 space-y-4 h-fit">
          <h2 className="text-base font-semibold text-slate-900">Order Summary</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-500">Units</span>
              <span className="font-semibold text-slate-900">{quantity}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Estimated Cost</span>
              <span className="font-semibold text-slate-900">
                {formatMoney(quantity * unitCost)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Readiness</span>
              <span
                className={`font-semibold ${
                  shortage ? "text-red-600" : "text-emerald-700"
                }`}
              >
                {shortage ? "Shortage" : "Ready"}
              </span>
            </div>
          </div>

          <button
            type="button"
            disabled={shortage}
            onClick={() =>
              setStartedMsg(
                `Production order for ${quantity} units of ${selected?.name || "product"} started.`
              )
            }
            className="w-full rounded-lg bg-cyan-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-cyan-800 disabled:opacity-50 cursor-pointer"
          >
            Start Production
          </button>
          {shortage && (
            <p className="text-xs text-amber-700">
              Insufficient component stock. Production cannot start.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

export function PurchasesView({ data }: { data: BootstrapData }) {
  const [supplier, setSupplier] = useState(data.suppliers[0] || "A.B.S. Enterprises");
  const [message, setMessage] = useState<string | null>(null);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Purchases</h1>
        <p className="text-sm text-slate-500">
          Supplier orders and capacitor component receipts
        </p>
      </div>

      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      <div className="rounded-2xl glass-panel overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="py-3 px-4">PO Number</th>
              <th className="py-3 px-4">Supplier</th>
              <th className="py-3 px-4">Date</th>
              <th className="py-3 px-4">Amount</th>
              <th className="py-3 px-4">Delivery</th>
              <th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.purchases.map((po) => (
              <tr key={po.po_number}>
                <td className="py-3 px-4 font-mono text-xs font-semibold text-slate-900">
                  {po.po_number}
                </td>
                <td className="py-3 px-4 text-slate-800">{po.supplier}</td>
                <td className="py-3 px-4 text-slate-600">{po.date}</td>
                <td className="py-3 px-4 font-medium text-slate-900">
                  {formatMoney(po.amount)}
                </td>
                <td className="py-3 px-4 text-slate-600">{po.delivery}</td>
                <td className="py-3 px-4">
                  <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                    {po.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-2xl glass-panel p-5 flex flex-wrap items-end gap-3">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Supplier
          </label>
          <select
            value={supplier}
            onChange={(e) => setSupplier(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
          >
            {data.suppliers.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          onClick={() => setMessage(`Purchase order draft created for ${supplier}.`)}
          className="rounded-lg bg-cyan-700 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-800 cursor-pointer"
        >
          Create Purchase Order
        </button>
      </div>
    </div>
  );
}

export function DirectoryView({
  title,
  rows,
}: {
  title: string;
  rows: string[];
}) {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="text-sm text-slate-500">Manage {title.toLowerCase()} records</p>
      </div>
      <div className="rounded-2xl glass-panel overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="py-3 px-4">Name</th>
              <th className="py-3 px-4">Contact</th>
              <th className="py-3 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((name) => (
              <tr key={name}>
                <td className="py-3 px-4 font-medium text-slate-900">{name}</td>
                <td className="py-3 px-4 text-slate-600">
                  {name.toLowerCase().replace(/\s+/g, "")}@example.com
                </td>
                <td className="py-3 px-4">
                  <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                    Active
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function ReportsView({ data }: { data: BootstrapData }) {
  const reports = [
    {
      title: "Inventory Report",
      rows: data.products as unknown as Record<string, unknown>[],
      filename: "inventory.csv",
    },
    {
      title: "Raw Materials Report",
      rows: data.materials as unknown as Record<string, unknown>[],
      filename: "raw-materials.csv",
    },
    {
      title: "Sales Report",
      rows: data.orders as unknown as Record<string, unknown>[],
      filename: "sales.csv",
    },
    {
      title: "Expense Report",
      rows: data.expenses,
      filename: "expenses.csv",
    },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Reports</h1>
        <p className="text-sm text-slate-500">Generate and export CSV business reports</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {reports.map((rep) => (
          <div
            key={rep.title}
            className="rounded-2xl glass-panel p-5 flex items-center justify-between"
          >
            <div>
              <h2 className="text-base font-semibold text-slate-900">{rep.title}</h2>
              <p className="text-xs text-slate-500 mt-1">
                {rep.rows.length} records · CSV export
              </p>
            </div>
            <button
              type="button"
              onClick={() => downloadCsv(rep.rows, rep.filename)}
              className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Download
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

export function CategoriesView({ data }: { data: BootstrapData }) {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Product Categories</h1>
        <p className="text-sm text-slate-500">
          Capacitor product lines and model counts
        </p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {data.categories.map((cat) => {
          const items = data.products.filter((p) => p.category === cat);
          const units = items.reduce((acc, p) => acc + p.stock, 0);
          return (
            <div key={cat} className="rounded-2xl glass-panel p-5">
              <h2 className="text-sm font-semibold text-slate-900">{cat}</h2>
              <p className="mt-2 text-2xl font-bold text-cyan-600">{items.length}</p>
              <p className="text-xs text-slate-500 mt-1">
                models · {units.toLocaleString()} units in stock
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function InfoView({
  title,
  subtitle,
  message,
}: {
  title: string;
  subtitle: string;
  message: string;
}) {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="text-sm text-slate-500">{subtitle}</p>
      </div>
      <div className="rounded-2xl glass-panel p-6 text-sm text-slate-600">
        {message}
      </div>
    </div>
  );
}
