import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "StockSync — Inventory & Manufacturing Management",
  description:
    "Capacitor manufacturing inventory, raw materials, orders, and team access control.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
