export type UserRole = "admin" | "employee";

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  must_change_password: boolean;
  avatar_url?: string | null;
  created_at?: string;
}

export interface Product {
  id: number;
  name: string;
  sku: string;
  category: string;
  packing: string;
  price?: number;
  cost?: number;
  stock: number;
  min: number;
  status: string;
}

export interface Material {
  id: number;
  name: string;
  sku: string;
  unit: string;
  stock: number;
  cost?: number;
  reorder: number;
  supplier?: string;
}

export interface Order {
  id: string;
  customer: string;
  date: string;
  amount: number;
  status: string;
  items: number;
}

export interface Purchase {
  po_number: string;
  supplier: string;
  date: string;
  amount: number;
  delivery: string;
  status: string;
}

export interface NotificationItem {
  title: string;
  detail: string;
}

export interface BootstrapData {
  mode: string;
  version: number | null;
  products: Product[];
  materials: Material[];
  orders: Order[];
  expenses: Record<string, unknown>[];
  categories: string[];
  suppliers: string[];
  customers: string[];
  purchases: Purchase[];
  notifications: NotificationItem[];
}

export interface StockHistoryItem {
  id: number;
  created_at: string;
  affected_type: string;
  affected_id: string;
  details: {
    before?: number;
    after?: number;
    name?: string;
  };
}

export interface AuditLogItem {
  id: number;
  created_at: string;
  actor_email?: string;
  actor_id?: number;
  action: string;
  affected_type: string;
  affected_id: string;
  details: Record<string, unknown>;
}
