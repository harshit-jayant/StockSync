"use client";

import { useState } from "react";
import { AuditLogsView, EmployeeManagementView } from "@/components/AdminViews";
import { MaterialsView } from "@/components/MaterialsView";
import {
  BomView,
  CategoriesView,
  DirectoryView,
  InfoView,
  ProductionView,
  PurchasesView,
} from "@/components/OperationsViews";
import { OrdersView } from "@/components/OrdersView";
import { ProductsView } from "@/components/ProductsView";
import { BootstrapData, User } from "@/lib/types";

function TabBar({
  tabs,
  active,
  onChange,
}: {
  tabs: string[];
  active: string;
  onChange: (tab: string) => void;
}) {
  return (
    <div
      role="tablist"
      className="inline-flex flex-wrap gap-1 rounded-xl glass-panel p-1"
    >
      {tabs.map((tab) => {
        const isActive = tab === active;
        return (
          <button
            key={tab}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(tab)}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition-colors duration-150 cursor-pointer focus-visible:outline-2 focus-visible:outline-cyan-600 ${
              isActive
                ? "bg-cyan-700 text-white"
                : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
            }`}
          >
            {tab}
          </button>
        );
      })}
    </div>
  );
}

export function InventoryHubView({
  user,
  data,
  query,
  onRefresh,
}: {
  user: User;
  data: BootstrapData;
  query: string;
  onRefresh: () => Promise<void>;
}) {
  const isAdmin = user.role === "admin";
  const tabs = isAdmin
    ? ["Finished Products", "Raw Materials", "AI Counting"]
    : ["Products", "Categories", "Raw Materials", "Storage Locations"];
  const [activeTab, setActiveTab] = useState(tabs[0]);

  return (
    <div className="space-y-5">
      <TabBar tabs={tabs} active={activeTab} onChange={setActiveTab} />

      {(activeTab === "Finished Products" || activeTab === "Products") && (
        <ProductsView
          products={data.products}
          categories={data.categories}
          query={query}
          readOnly={!isAdmin}
          onRefresh={onRefresh}
        />
      )}
      {activeTab === "Raw Materials" && (
        <MaterialsView
          materials={data.materials}
          suppliers={data.suppliers}
          query={query}
          readOnly={!isAdmin}
          onRefresh={onRefresh}
        />
      )}
      {activeTab === "Categories" && <CategoriesView data={data} />}
      {activeTab === "Storage Locations" && (
        <InfoView
          title="Storage Locations"
          subtitle="Read-only view of configured inventory locations"
          message="Storage locations are not yet represented in the current inventory data model."
        />
      )}
      {activeTab === "AI Counting" && (
        <InfoView
          title="AI Inventory Counting"
          subtitle="Planned visual stock counting module"
          message="AI Inventory Counting is reserved for future camera-based batch counting."
        />
      )}
    </div>
  );
}

export function ManufacturingHubView({ data }: { data: BootstrapData }) {
  const tabs = ["Production", "Bill of Materials"];
  const [activeTab, setActiveTab] = useState(tabs[0]);

  return (
    <div className="space-y-5">
      <TabBar tabs={tabs} active={activeTab} onChange={setActiveTab} />
      {activeTab === "Production" ? (
        <ProductionView data={data} />
      ) : (
        <BomView data={data} />
      )}
    </div>
  );
}

export function OrdersPartnersHubView({
  data,
  query,
  onRefresh,
}: {
  data: BootstrapData;
  query: string;
  onRefresh: () => Promise<void>;
}) {
  const tabs = ["Sales & Orders", "Purchases", "Customers", "Suppliers"];
  const [activeTab, setActiveTab] = useState(tabs[0]);

  return (
    <div className="space-y-5">
      <TabBar tabs={tabs} active={activeTab} onChange={setActiveTab} />
      {activeTab === "Sales & Orders" && (
        <OrdersView orders={data.orders} query={query} onRefresh={onRefresh} />
      )}
      {activeTab === "Purchases" && <PurchasesView data={data} />}
      {activeTab === "Customers" && (
        <DirectoryView title="Customers" rows={data.customers} />
      )}
      {activeTab === "Suppliers" && (
        <DirectoryView title="Suppliers" rows={data.suppliers} />
      )}
    </div>
  );
}

export function TeamAdminHubView({
  user,
  data,
}: {
  user: User;
  data: BootstrapData;
}) {
  const tabs = ["Employees", "Audit Logs", "Settings"];
  const [activeTab, setActiveTab] = useState(tabs[0]);

  return (
    <div className="space-y-5">
      <TabBar tabs={tabs} active={activeTab} onChange={setActiveTab} />
      {activeTab === "Employees" && <EmployeeManagementView currentUser={user} />}
      {activeTab === "Audit Logs" && <AuditLogsView />}
      {activeTab === "Settings" && (
        <InfoView
          title="Settings"
          subtitle="Runtime & storage configuration"
          message={`Current storage mode: ${data.mode}. Version: ${data.version ?? "local"}.`}
        />
      )}
    </div>
  );
}
