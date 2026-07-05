"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Package, Users, ShoppingCart, DollarSign, TrendingUp,
  TrendingDown, Eye, Settings, Bell,
} from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { adminAPI } from "@/lib/api";
import { useAuthStore } from "@/store/auth-store";
import { formatPrice } from "@/lib/utils";

interface DashboardData {
  total_revenue: number; total_orders: number; total_products: number;
  total_users: number; pending_orders: number; low_stock_products: number;
  revenue_today: number; orders_today: number; new_users_today: number;
}

export default function AdminDashboard() {
  const router = useRouter();
  const { isAdmin } = useAuthStore();
  const [data, setData] = useState<DashboardData | null>(null);
  const [recentOrders, setRecentOrders] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAdmin()) {
      router.push("/");
      return;
    }
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [statsRes, recentRes] = await Promise.all([
        adminAPI.dashboard(),
        adminAPI.recentOrders(),
      ]);
      setData(statsRes.data);
      setRecentOrders(recentRes.data || []);
    } catch (e) {
      console.error("Failed to load dashboard", e);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return <div className="container-custom py-8"><div className="h-64 bg-secondary rounded-xl animate-pulse" /></div>;
  }

  const stats = [
    { label: "Total Revenue", value: formatPrice(data?.total_revenue || 0), icon: DollarSign, color: "text-green-600", bg: "bg-green-100 dark:bg-green-900/20" },
    { label: "Total Orders", value: String(data?.total_orders || 0), icon: ShoppingCart, color: "text-blue-600", bg: "bg-blue-100 dark:bg-blue-900/20" },
    { label: "Total Products", value: String(data?.total_products || 0), icon: Package, color: "text-purple-600", bg: "bg-purple-100 dark:bg-purple-900/20" },
    { label: "Total Users", value: String(data?.total_users || 0), icon: Users, color: "text-orange-600", bg: "bg-orange-100 dark:bg-orange-900/20" },
    { label: "Pending Orders", value: String(data?.pending_orders || 0), icon: Eye, color: "text-yellow-600", bg: "bg-yellow-100 dark:bg-yellow-900/20" },
    { label: "Low Stock", value: String(data?.low_stock_products || 0), icon: TrendingDown, color: "text-red-600", bg: "bg-red-100 dark:bg-red-900/20" },
  ];

  return (
    <div className="container-custom py-8">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Admin Dashboard</h1>
        <div className="flex gap-2">
          <Button variant="outline" size="sm"><Settings className="h-4 w-4 mr-1" /> Settings</Button>
          <Button variant="outline" size="sm"><Bell className="h-4 w-4 mr-1" /> Notifications</Button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
        {stats.map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-4 space-y-2">
              <div className={`w-10 h-10 rounded-lg ${stat.bg} flex items-center justify-center`}>
                <stat.icon className={`h-5 w-5 ${stat.color}`} />
              </div>
              <p className="text-2xl font-bold">{stat.value}</p>
              <p className="text-xs text-muted-foreground">{stat.label}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Today's Stats */}
      <div className="grid md:grid-cols-3 gap-4 mb-8">
        {[
          { label: "Today's Revenue", value: formatPrice(data?.revenue_today || 0), icon: TrendingUp, color: "text-green-600" },
          { label: "Today's Orders", value: String(data?.orders_today || 0), icon: ShoppingCart, color: "text-blue-600" },
          { label: "New Users Today", value: String(data?.new_users_today || 0), icon: Users, color: "text-purple-600" },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">{stat.label}</p>
                <p className="text-xl font-bold">{stat.value}</p>
              </div>
              <stat.icon className={`h-8 w-8 ${stat.color}`} />
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Recent Orders */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <h2 className="font-semibold">Recent Orders</h2>
          <Button variant="outline" size="sm" onClick={() => router.push("/orders")}>View All</Button>
        </CardHeader>
        <CardContent>
          {recentOrders.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">No orders yet</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-muted-foreground">
                    <th className="text-left py-3 px-2 font-medium">Order</th>
                    <th className="text-left py-3 px-2 font-medium">Status</th>
                    <th className="text-right py-3 px-2 font-medium">Total</th>
                    <th className="text-right py-3 px-2 font-medium">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {recentOrders.slice(0, 5).map((order: any) => (
                    <tr key={order.id} className="border-b hover:bg-secondary/50">
                      <td className="py-3 px-2 font-medium">{order.order_number}</td>
                      <td className="py-3 px-2">
                        <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium capitalize ${
                          order.status === "delivered" ? "bg-green-100 text-green-800" :
                          order.status === "pending" ? "bg-yellow-100 text-yellow-800" :
                          order.status === "cancelled" ? "bg-red-100 text-red-800" :
                          "bg-blue-100 text-blue-800"
                        }`}>{order.status}</span>
                      </td>
                      <td className="py-3 px-2 text-right font-medium">{formatPrice(order.total)}</td>
                      <td className="py-3 px-2 text-right text-muted-foreground">{new Date(order.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
