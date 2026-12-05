"use client";

import {
  IconAlert,
  IconBoxes,
  IconShoppingBag,
  IconTrendingUp,
} from "@/components/Icons";
import { formatMoney } from "@/lib/api";
import { BootstrapData, Product, User } from "@/lib/types";

interface DashboardViewProps {
  user: User;
  data: BootstrapData;
  onNavigate: (page: string) => void;
}

function StockHealthDonut({
  inStockCount,
  lowStockCount,
}: {
  inStockCount: number;
  lowStockCount: number;
}) {
  const total = Math.max(inStockCount + lowStockCount, 1);
  const healthyPct = Math.round((inStockCount / total) * 100);
  const r = 36;
  const circumference = 2 * Math.PI * r;
  const healthyDash = (inStockCount / total) * circumference;

  return (
    <div className="flex items-center gap-4">
      <svg
        width="92"
        height="92"
        viewBox="0 0 92 92"
        role="img"
        aria-label={`${inStockCount} of ${total} products in stock (${healthyPct}% healthy), ${lowStockCount} low stock`}
        className="shrink-0"
      >
        <circle
          cx="46"
          cy="46"
          r={r}
          fill="none"
          stroke="#fde68a"
          strokeWidth="10"
        />
        <circle
          cx="46"
          cy="46"
          r={r}
          fill="none"
          stroke="var(--color-chart-primary)"
          strokeWidth="10"
          strokeDasharray={`${healthyDash} ${circumference}`}
          strokeLinecap="round"
          transform="rotate(-90 46 46)"
        />
        <text
          x="46"
          y="50"
          textAnchor="middle"
          className="fill-slate-900 text-sm font-bold"
        >
          {healthyPct}%
        </text>
      </svg>
      <div className="space-y-1 text-xs">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-cyan-700 inline-block" />
          <span className="text-slate-700 font-medium">
            In Stock: <strong className="text-slate-900">{inStockCount}</strong>
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-amber-400 inline-block" />
          <span className="text-slate-700 font-medium">
            Low Stock: <strong className="text-amber-800">{lowStockCount}</strong>
          </span>
        </div>
      </div>
    </div>
  );
}

function CategoryStockChart({
  products,
  categories,
}: {
  products: Product[];
  categories: string[];
}) {
  const rows = categories.map((cat) => {
    const items = products.filter((p) => p.category === cat);
    const units = items.reduce((acc, p) => acc + p.stock, 0);
    const lowCount = items.filter((p) => p.stock <= p.min).length;
    return { cat, units, models: items.length, lowCount };
  });
  const totalUnits = rows.reduce((acc, r) => acc + r.units, 0);
  const maxUnits = Math.max(...rows.map((r) => r.units), 1);

  return (
    <section
      className="rounded-2xl glass-panel p-5"
      aria-label={`Stock distribution across ${rows.length} categories totaling ${totalUnits.toLocaleString()} units`}
    >
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Stock Distribution by Category
          </h2>
          <p className="text-xs text-slate-600">
            Finished capacitor units across product lines
          </p>
        </div>
        <span className="text-xs font-semibold text-slate-700 tabular-nums">
          {products.length} SKUs · {totalUnits.toLocaleString()} units
        </span>
      </div>
      <div className="space-y-3.5">
        {rows.map((row) => {
          const pct = Math.max(4, Math.round((row.units / maxUnits) * 100));
          return (
            <div key={row.cat} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-800 truncate pr-3">
                  {row.cat}
                </span>
                <span className="text-slate-600 shrink-0 tabular-nums">
                  <strong className="text-slate-900">{row.units.toLocaleString()}</strong>{" "}
                  units · {row.models} models
                  {row.lowCount > 0 && (
                    <span className="ml-2 text-amber-800 font-semibold">
                      ({row.lowCount} low)
                    </span>
                  )}
                </span>
              </div>
              <div
                className="h-2.5 w-full rounded-full bg-slate-200/70 overflow-hidden"
                role="progressbar"
                aria-valuenow={row.units}
                aria-valuemin={0}
                aria-valuemax={maxUnits}
                aria-label={`${row.cat}: ${row.units} units`}
              >
                <div
                  className="h-full rounded-full bg-cyan-700 transition-all duration-300"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

export function DashboardView({ user, data, onNavigate }: DashboardViewProps) {
  const lowProducts = data.products.filter((p) => p.stock <= p.min);
  const inStockProducts = data.products.length - lowProducts.length;
  const lowMaterials = data.materials.filter((m) => m.stock <= m.reorder);
  const totalUnits = data.products.reduce((acc, p) => acc + p.stock, 0);

  if (user.role !== "admin") {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Factory Floor Dashboard</h1>
          <p className="text-sm text-slate-600">
            Live finished goods and raw material availability
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-8 rounded-2xl glass-panel p-6 flex flex-wrap items-center justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Total Finished Inventory
              </p>
              <p className="mt-2 text-4xl font-bold text-slate-900 tabular-nums">
                {totalUnits.toLocaleString()} units
              </p>
              <p className="mt-1.5 text-sm text-slate-600">
                Across {data.products.length} capacitor models and {data.materials.length} raw materials
              </p>
            </div>
            <StockHealthDonut
              inStockCount={inStockProducts}
              lowStockCount={lowProducts.length}
            />
          </div>

          <div className="lg:col-span-4 flex flex-col gap-4">
            <div className="rounded-2xl glass-panel p-4 flex items-center justify-between flex-1">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Low Stock Products
                </p>
                <p className="mt-1 text-2xl font-bold text-amber-800 tabular-nums">
                  {lowProducts.length}
                </p>
              </div>
              <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
                <IconAlert className="w-5 h-5" />
              </div>
            </div>
            <div className="rounded-2xl glass-panel p-4 flex items-center justify-between flex-1">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Low Stock Materials
                </p>
                <p className="mt-1 text-2xl font-bold text-amber-800 tabular-nums">
                  {lowMaterials.length}
                </p>
              </div>
              <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
                <IconBoxes className="w-5 h-5" />
              </div>
            </div>
          </div>
        </div>

        <CategoryStockChart products={data.products} categories={data.categories} />

        <div className="rounded-2xl glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Low Stock Alerts</h2>
            <button
              type="button"
              onClick={() => onNavigate("Inventory")}
              className="text-xs font-semibold text-cyan-700 hover:text-cyan-800 transition-colors duration-150 cursor-pointer"
            >
              View full inventory →
            </button>
          </div>
          {lowProducts.length === 0 ? (
            <p className="text-sm text-slate-600">All products are above minimum stock.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <caption className="sr-only">Low stock products</caption>
                <thead className="text-xs uppercase text-slate-600 border-b border-slate-200/70">
                  <tr>
                    <th scope="col" className="py-2 pr-4">Product</th>
                    <th scope="col" className="py-2 pr-4">SKU</th>
                    <th scope="col" className="py-2 pr-4">Stock</th>
                    <th scope="col" className="py-2">Min Level</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {lowProducts.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{item.name}</td>
                      <td className="py-2.5 pr-4 font-mono text-xs text-slate-600">{item.sku}</td>
                      <td className="py-2.5 pr-4 text-amber-800 font-semibold">{item.stock}</td>
                      <td className="py-2.5 text-slate-600">{item.min}</td>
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

  const totalStockValue =
    data.products.reduce((acc, p) => acc + Number(p.cost ?? 0) * p.stock, 0) +
    data.materials.reduce((acc, m) => acc + Number(m.cost ?? 0) * m.stock, 0);
  const activeOrders = data.orders.filter((o) => o.status !== "Delivered");
  const totalSales = data.orders.reduce((acc, o) => acc + Number(o.amount ?? 0), 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Executive Dashboard</h1>
        <p className="text-sm text-slate-600">
          Real-time overview of inventory valuation, alerts, and sales orders
        </p>
      </div>

      {/* Band 1: Hero valuation + stock health donut (8 cols) & secondary KPI stack (4 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 rounded-2xl glass-panel p-6 flex flex-wrap items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-cyan-800">
              <IconTrendingUp className="w-4 h-4" />
              <span>Total Inventory Valuation</span>
            </div>
            <p className="mt-2 text-4xl font-bold text-slate-900 tabular-nums">
              {formatMoney(totalStockValue)}
            </p>
            <p className="mt-1.5 text-sm text-slate-600">
              {totalUnits.toLocaleString()} finished units across {data.products.length} SKUs + {data.materials.length} raw materials
            </p>
          </div>
          <StockHealthDonut
            inStockCount={inStockProducts}
            lowStockCount={lowProducts.length}
          />
        </div>

        <div className="lg:col-span-4 flex flex-col gap-4">
          <div className="rounded-2xl glass-panel p-4 flex items-center justify-between flex-1">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Active Orders
              </p>
              <p className="mt-1 text-2xl font-bold text-cyan-800 tabular-nums">
                {activeOrders.length}
              </p>
              <p className="text-xs text-slate-600">
                Pipeline: {formatMoney(totalSales)}
              </p>
            </div>
            <div className="w-10 h-10 rounded-lg bg-cyan-50 text-cyan-800 flex items-center justify-center shrink-0">
              <IconShoppingBag className="w-5 h-5" />
            </div>
          </div>

          <div className="rounded-2xl glass-panel p-4 flex items-center justify-between flex-1">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Low Stock Alerts
              </p>
              <p className="mt-1 text-2xl font-bold text-amber-800 tabular-nums">
                {lowProducts.length + lowMaterials.length}
              </p>
              <p className="text-xs text-slate-600">
                {lowProducts.length} products · {lowMaterials.length} materials
              </p>
            </div>
            <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center shrink-0">
              <IconAlert className="w-5 h-5" />
            </div>
          </div>
        </div>
      </div>

      {/* Band 2: Category distribution */}
      <CategoryStockChart products={data.products} categories={data.categories} />

      {/* Band 3: Detail tables & alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Sales Orders</h2>
            <button
              type="button"
              onClick={() => onNavigate("Orders & Partners")}
              className="text-xs font-semibold text-cyan-800 hover:text-cyan-900 transition-colors duration-150 cursor-pointer"
            >
              Manage orders →
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <caption className="sr-only">Recent customer sales orders</caption>
              <thead className="text-xs uppercase text-slate-600 border-b border-slate-200/70">
                <tr>
                  <th scope="col" className="py-2 pr-3">Order</th>
                  <th scope="col" className="py-2 pr-3">Customer</th>
                  <th scope="col" className="py-2 pr-3">Amount</th>
                  <th scope="col" className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.orders.slice(0, 5).map((order) => (
                  <tr key={order.id}>
                    <td className="py-2.5 pr-3 font-mono text-xs font-semibold text-slate-800">
                      {order.id}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-700">{order.customer}</td>
                    <td className="py-2.5 pr-3 font-medium text-slate-900 tabular-nums">
                      {formatMoney(order.amount)}
                    </td>
                    <td className="py-2.5">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          order.status === "Delivered"
                            ? "bg-emerald-100 text-emerald-900"
                            : order.status === "Shipped"
                            ? "bg-cyan-100 text-cyan-900"
                            : "bg-slate-100 text-slate-800"
                        }`}
                      >
                        {order.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-2xl glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-900">Low Stock Items</h2>
            <button
              type="button"
              onClick={() => onNavigate("Inventory")}
              className="text-xs font-semibold text-cyan-800 hover:text-cyan-900 transition-colors duration-150 cursor-pointer"
            >
              Manage products →
            </button>
          </div>
          <div className="space-y-2.5">
            {lowProducts.slice(0, 4).map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between rounded-lg border border-amber-200/80 bg-amber-50/85 px-3.5 py-2.5 text-sm"
              >
                <div>
                  <p className="font-medium text-slate-900">{item.name}</p>
                  <p className="text-xs font-mono text-slate-600">{item.sku}</p>
                </div>
                <span className="font-semibold text-amber-800 tabular-nums">
                  {item.stock} / min {item.min}
                </span>
              </div>
            ))}
            {lowMaterials.map((item) => (
              <div
                key={`mat-${item.id}`}
                className="flex items-center justify-between rounded-lg border border-red-200/80 bg-red-50/85 px-3.5 py-2.5 text-sm"
              >
                <div>
                  <p className="font-medium text-slate-900">{item.name} (Material)</p>
                  <p className="text-xs font-mono text-slate-600">{item.sku}</p>
                </div>
                <span className="font-semibold text-red-800 tabular-nums">
                  {item.stock} {item.unit} / min {item.reorder}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
