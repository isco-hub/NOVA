"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { User, Package, Heart, MapPin, LogOut, Bell, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { useAuthStore } from "@/store/auth-store";

const tabs = [
  { id: "profile", label: "Profile", icon: User },
  { id: "orders", label: "Orders", icon: Package },
  { id: "addresses", label: "Addresses", icon: MapPin },
  { id: "wishlist", label: "Wishlist", icon: Heart },
  { id: "security", label: "Security", icon: Shield },
  { id: "notifications", label: "Notifications", icon: Bell },
];

export default function ProfilePage() {
  const router = useRouter();
  const { user, isAuthenticated, logout } = useAuthStore();
  const [activeTab, setActiveTab] = useState("profile");

  useEffect(() => {
    if (!isAuthenticated()) router.push("/auth/login");
  }, []);

  if (!user) return null;

  return (
    <div className="container-custom py-8">
      <h1 className="text-2xl font-bold mb-6">My Account</h1>
      <div className="grid md:grid-cols-4 gap-8">
        <nav className="space-y-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${activeTab === tab.id ? "bg-primary text-primary-foreground" : "hover:bg-secondary"}`}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          ))}
          <button onClick={() => { logout(); router.push("/"); }} className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium text-destructive hover:bg-destructive/10">
            <LogOut className="h-4 w-4" /> Sign Out
          </button>
        </nav>

        <div className="md:col-span-3">
          {activeTab === "profile" && (
            <Card>
              <CardHeader><h2 className="font-semibold">Profile Information</h2></CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-4">
                  <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center">
                    <User className="h-8 w-8 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium">{user.first_name || user.email}</p>
                    <p className="text-sm text-muted-foreground">{user.email}</p>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4 pt-4 border-t">
                  <div><label className="text-sm text-muted-foreground">First Name</label><p>{user.first_name || "—"}</p></div>
                  <div><label className="text-sm text-muted-foreground">Last Name</label><p>{user.last_name || "—"}</p></div>
                  <div><label className="text-sm text-muted-foreground">Email</label><p>{user.email}</p></div>
                </div>
              </CardContent>
            </Card>
          )}
          {activeTab === "orders" && (
            <Card>
              <CardHeader><h2 className="font-semibold">My Orders</h2></CardHeader>
              <CardContent>
                <p className="text-muted-foreground text-sm">
                  <Link href="/orders" className="text-primary hover:underline">View all orders</Link>
                </p>
              </CardContent>
            </Card>
          )}
          {activeTab === "addresses" && (
            <Card>
              <CardHeader><h2 className="font-semibold">My Addresses</h2></CardHeader>
              <CardContent>
                <p className="text-muted-foreground text-sm">
                  <Link href="/profile/addresses" className="text-primary hover:underline">Manage addresses</Link>
                </p>
              </CardContent>
            </Card>
          )}
          {activeTab === "wishlist" && (
            <Card>
              <CardHeader><h2 className="font-semibold">My Wishlist</h2></CardHeader>
              <CardContent>
                <p className="text-muted-foreground text-sm">
                  <Link href="/wishlist" className="text-primary hover:underline">View wishlist</Link>
                </p>
              </CardContent>
            </Card>
          )}
          {activeTab === "security" && (
            <Card>
              <CardHeader><h2 className="font-semibold">Security</h2></CardHeader>
              <CardContent className="space-y-4">
                <Button variant="outline">Change Password</Button>
                <Button variant="outline">Enable Two-Factor Authentication</Button>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
