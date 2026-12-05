"use client";

import React from "react";
import {
  IconBarChart,
  IconBoxes,
  IconDashboard,
  IconFactory,
  IconHistory,
  IconLogOut,
  IconShield,
  IconShoppingBag,
} from "@/components/Icons";
import { User } from "@/lib/types";

export const ADMIN_NAV_ITEMS = [
  "Dashboard",
  "Inventory",
  "Manufacturing",
  "Orders & Partners",
  "Reports",
  "Team & Admin",
] as const;

export const EMPLOYEE_NAV_ITEMS = [
  "Dashboard",
  "Inventory",
  "Stock History",
] as const;

const NAV_ICONS: Record<string, React.ReactNode> = {
  Dashboard: <IconDashboard className="w-[18px] h-[18px]" />,
  Inventory: <IconBoxes className="w-[18px] h-[18px]" />,
  Manufacturing: <IconFactory className="w-[18px] h-[18px]" />,
  "Orders & Partners": <IconShoppingBag className="w-[18px] h-[18px]" />,
  Reports: <IconBarChart className="w-[18px] h-[18px]" />,
  "Team & Admin": <IconShield className="w-[18px] h-[18px]" />,
  "Stock History": <IconHistory className="w-[18px] h-[18px]" />,
};

interface SidebarProps {
  user: User;
  activePage: string;
  onSelectPage: (page: string) => void;
  onEditProfile: () => void;
  onLogout: () => void;
  mode: string;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export function Sidebar({
  user,
  activePage,
  onSelectPage,
  onEditProfile,
  onLogout,
  mode,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const items = user.role === "admin" ? ADMIN_NAV_ITEMS : EMPLOYEE_NAV_ITEMS;
  const initials = (user.full_name || user.email || "U")
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("");

  const sidebarContent = (
    <aside className="w-64 shrink-0 glass-sidebar flex flex-col justify-between h-full">
      <div className="overflow-y-auto">
        <div className="px-5 py-5 border-b border-slate-200/60">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-cyan-700 text-white flex items-center justify-center">
                <IconBoxes className="w-4 h-4" />
              </div>
              <span className="text-lg font-bold tracking-tight text-slate-900">
                StockSync
              </span>
            </div>
            <span className="rounded-full bg-cyan-50 border border-cyan-200 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-cyan-800">
              {mode}
            </span>
          </div>
          <p className="mt-2 text-xs font-medium text-slate-500">
            {user.role === "admin" ? "Administrator Workspace" : "Factory Employee"}
          </p>
        </div>

        <nav className="p-3 space-y-1" aria-label="Primary Navigation">
          {items.map((item) => {
            const active = activePage === item;
            return (
              <button
                key={item}
                type="button"
                onClick={() => {
                  onSelectPage(item);
                  onCloseMobile?.();
                }}
                className={`w-full flex items-center gap-3 text-left px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors duration-150 cursor-pointer focus-visible:outline-2 focus-visible:outline-cyan-600 ${
                  active
                    ? "bg-cyan-50 text-cyan-800 font-semibold border border-cyan-200/70"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent"
                }`}
              >
                <span className={active ? "text-cyan-700" : "text-slate-400"}>
                  {NAV_ICONS[item]}
                </span>
                <span>{item}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-slate-200/60 space-y-2.5 bg-white/30">
        <button
          type="button"
          onClick={() => {
            onEditProfile();
            onCloseMobile?.();
          }}
          title="Edit profile, photo & password"
          className="w-full flex items-center gap-3 rounded-lg p-1.5 -m-1.5 text-left hover:bg-slate-100 transition-colors duration-150 cursor-pointer focus-visible:outline-2 focus-visible:outline-cyan-600"
        >
          {user.avatar_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={user.avatar_url}
              alt={user.full_name}
              className="w-9 h-9 rounded-full object-cover border border-slate-200 shrink-0"
            />
          ) : (
            <div className="w-9 h-9 rounded-full bg-cyan-700 text-white text-xs font-bold flex items-center justify-center shrink-0">
              {initials}
            </div>
          )}
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold text-slate-900 truncate">
              {user.full_name}
            </p>
            <p className="text-xs text-slate-500 truncate">{user.email}</p>
            <p className="text-[11px] font-medium text-cyan-700 mt-0.5">
              Edit profile
            </p>
          </div>
        </button>
        <button
          type="button"
          onClick={onLogout}
          className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition-colors duration-150 cursor-pointer focus-visible:outline-2 focus-visible:outline-cyan-600"
        >
          <IconLogOut className="w-3.5 h-3.5 text-slate-500" />
          <span>Sign out</span>
        </button>
      </div>
    </aside>
  );

  return (
    <>
      <div className="hidden md:block shrink-0 sticky top-0 h-screen">{sidebarContent}</div>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-50 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
}
