"use client";

import { useCallback, useEffect, useState } from "react";
import { StockHistoryView } from "@/components/AdminViews";
import { ChangePasswordView } from "@/components/ChangePasswordView";
import { DashboardView } from "@/components/DashboardView";
import {
  InventoryHubView,
  ManufacturingHubView,
  OrdersPartnersHubView,
  TeamAdminHubView,
} from "@/components/GroupedViews";
import { IconBell, IconMenu, IconSearch } from "@/components/Icons";
import { LoginView } from "@/components/LoginView";
import { ReportsView } from "@/components/OperationsViews";
import { ProfileModal } from "@/components/ProfileModal";
import { Sidebar } from "@/components/Sidebar";
import { apiFetch, ApiError } from "@/lib/api";
import { BootstrapData, User } from "@/lib/types";

export default function HomePage() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [data, setData] = useState<BootstrapData | null>(null);
  const [dataError, setDataError] = useState<string | null>(null);
  const [activePage, setActivePage] = useState("Dashboard");
  const [searchQuery, setSearchQuery] = useState("");
  const [showNotifications, setShowNotifications] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);

  const loadBootstrap = useCallback(async () => {
    setDataError(null);
    try {
      const res = await apiFetch<BootstrapData>("/api/bootstrap");
      setData(res);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setUser(null);
        setData(null);
      } else {
        setDataError(err instanceof ApiError ? err.message : "Failed to load data.");
      }
    }
  }, []);

  useEffect(() => {
    apiFetch<{ user: User }>("/api/auth/me")
      .then((res) => setUser(res.user))
      .catch(() => setUser(null))
      .finally(() => setAuthChecked(true));
  }, []);

  useEffect(() => {
    if (user && !user.must_change_password) {
      loadBootstrap();
    }
  }, [user, loadBootstrap]);

  async function handleLogout() {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore logout network errors
    }
    setUser(null);
    setData(null);
    setActivePage("Dashboard");
  }

  if (!authChecked) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading StockSync...
      </div>
    );
  }

  if (!user) {
    return (
      <LoginView
        onSuccess={(loggedInUser) => {
          setUser(loggedInUser);
          setActivePage("Dashboard");
        }}
      />
    );
  }

  if (user.must_change_password) {
    return (
      <ChangePasswordView
        user={user}
        onSuccess={(updatedUser) => setUser(updatedUser)}
        onLogout={handleLogout}
      />
    );
  }

  const isAdmin = user.role === "admin";

  return (
    <div className="min-h-screen flex glass-canvas text-slate-900">
      <Sidebar
        user={user}
        activePage={activePage}
        onSelectPage={(page) => {
          setActivePage(page);
          setShowNotifications(false);
        }}
        onEditProfile={() => setShowProfileModal(true)}
        onLogout={handleLogout}
        mode={data?.mode || "local"}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 glass-topbar px-4 sm:px-6 flex items-center justify-between gap-3 sticky top-0 z-10">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="md:hidden rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 cursor-pointer"
            >
              <IconMenu className="w-5 h-5" />
            </button>

            <div className="relative w-full max-w-md">
              <IconSearch className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search products, SKUs, materials, or orders..."
                className="w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:bg-white focus:border-cyan-600 focus:outline-none focus:ring-2 focus:ring-cyan-100 transition-colors duration-150"
              />
            </div>
          </div>

          <div className="relative flex items-center gap-3">
            <button
              type="button"
              onClick={() => setShowNotifications((prev) => !prev)}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors duration-150 cursor-pointer focus-visible:outline-2 focus-visible:outline-cyan-600"
            >
              <IconBell className="w-4 h-4 text-slate-500" />
              <span>Alerts</span>
              <span className="rounded-full bg-cyan-50 border border-cyan-200 px-1.5 py-0.5 text-[11px] font-bold text-cyan-800">
                {data?.notifications.length ?? 0}
              </span>
            </button>

            {showNotifications && data && (
              <div className="absolute right-0 top-12 z-20 w-80 rounded-2xl glass-modal p-3 space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 px-1">
                  Notifications
                </p>
                {data.notifications.map((n, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs"
                  >
                    <p className="font-semibold text-slate-900">{n.title}</p>
                    <p className="text-slate-600 mt-0.5">{n.detail}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {dataError && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {dataError}
            </div>
          )}

          {!data ? (
            <div className="text-sm text-slate-600">Loading workspace data...</div>
          ) : activePage === "Dashboard" ? (
            <DashboardView user={user} data={data} onNavigate={setActivePage} />
          ) : activePage === "Inventory" ? (
            <InventoryHubView
              user={user}
              data={data}
              query={searchQuery}
              onRefresh={loadBootstrap}
            />
          ) : activePage === "Manufacturing" && isAdmin ? (
            <ManufacturingHubView data={data} />
          ) : activePage === "Orders & Partners" && isAdmin ? (
            <OrdersPartnersHubView
              data={data}
              query={searchQuery}
              onRefresh={loadBootstrap}
            />
          ) : activePage === "Reports" && isAdmin ? (
            <ReportsView data={data} />
          ) : activePage === "Team & Admin" && isAdmin ? (
            <TeamAdminHubView user={user} data={data} />
          ) : activePage === "Stock History" ? (
            <StockHistoryView />
          ) : (
            <DashboardView user={user} data={data} onNavigate={setActivePage} />
          )}
        </main>

        <footer className="px-6 py-3 border-t border-white/60 text-xs text-slate-600 flex flex-wrap items-center justify-between gap-2 max-w-7xl w-full mx-auto">
          <span>StockSync Inventory &amp; Manufacturing</span>
          <span>
            Mode: {data?.mode ?? "local"} · {data?.products.length ?? 0} SKUs ·{" "}
            {data?.materials.length ?? 0} raw materials
          </span>
        </footer>
      </div>

      {showProfileModal && (
        <ProfileModal
          user={user}
          onClose={() => setShowProfileModal(false)}
          onUserUpdated={(updatedUser) => setUser(updatedUser)}
        />
      )}
    </div>
  );
}
