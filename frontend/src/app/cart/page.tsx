"use client";

import { useEffect } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Trash2, ShoppingBag, ArrowLeft, Minus, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useCartStore } from "@/store/cart-store";
import { formatPrice, getImageUrl } from "@/lib/utils";

export default function CartPage() {
  const { items, loading, fetchCart, updateItem, removeItem, clearCart, getSubtotal } = useCartStore();

  useEffect(() => {
    fetchCart();
  }, []);

  if (loading) {
    return (
      <div className="container-custom py-8">
        <div className="animate-pulse space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 bg-secondary rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="container-custom py-16 text-center space-y-6">
        <ShoppingBag className="h-16 w-16 mx-auto text-muted-foreground" />
        <h1 className="text-2xl font-bold">Your cart is empty</h1>
        <p className="text-muted-foreground">Looks like you haven't added anything yet.</p>
        <Link href="/products"><Button size="lg">Continue Shopping</Button></Link>
      </div>
    );
  }

  const subtotal = getSubtotal();
  const shipping = subtotal > 50 ? 0 : 5.99;
  const total = subtotal + shipping;

  return (
    <div className="container-custom py-8">
      <h1 className="text-2xl font-bold mb-6">Shopping Cart ({items.length} items)</h1>
      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-4">
          {items.map((item) => (
            <motion.div key={item.id} layout initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
              <Card>
                <CardContent className="flex gap-4 p-4">
                  <Link href={`/products/${item.product_slug}`} className="w-20 h-20 rounded-lg bg-secondary/30 overflow-hidden flex-shrink-0">
                    <img src={getImageUrl(item.product_image)} alt={item.product_name} className="w-full h-full object-cover" />
                  </Link>
                  <div className="flex-1 min-w-0">
                    <Link href={`/products/${item.product_slug}`}>
                      <h3 className="font-medium truncate hover:text-primary">{item.product_name}</h3>
                    </Link>
                    <p className="text-sm font-bold text-primary mt-1">{formatPrice(item.price)}</p>
                    <div className="flex items-center gap-4 mt-2">
                      <div className="flex items-center border rounded-lg">
                        <button onClick={() => updateItem(item.id, Math.max(1, item.quantity - 1))} className="p-1.5 hover:bg-secondary">
                          <Minus className="h-3 w-3" />
                        </button>
                        <span className="px-3 text-sm font-medium">{item.quantity}</span>
                        <button onClick={() => updateItem(item.id, item.quantity + 1)} className="p-1.5 hover:bg-secondary">
                          <Plus className="h-3 w-3" />
                        </button>
                      </div>
                      <button onClick={() => removeItem(item.id)} className="text-destructive hover:text-destructive/80">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="font-bold">{formatPrice(item.price * item.quantity)}</p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
          <div className="flex gap-4">
            <Link href="/products"><Button variant="outline"><ArrowLeft className="h-4 w-4 mr-2" /> Continue Shopping</Button></Link>
            <Button variant="ghost" onClick={clearCart} className="text-destructive">Clear Cart</Button>
          </div>
        </div>

        <div>
          <Card>
            <CardContent className="p-6 space-y-4">
              <h2 className="font-semibold text-lg">Order Summary</h2>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Subtotal</span>
                  <span>{formatPrice(subtotal)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Shipping</span>
                  <span>{shipping === 0 ? "Free" : formatPrice(shipping)}</span>
                </div>
                {subtotal < 50 && (
                  <p className="text-xs text-muted-foreground">Free shipping on orders over $50</p>
                )}
                <div className="border-t pt-2 flex justify-between font-bold text-lg">
                  <span>Total</span>
                  <span>{formatPrice(total)}</span>
                </div>
              </div>
              <Link href="/checkout">
                <Button size="lg" className="w-full">Proceed to Checkout</Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
