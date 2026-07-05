"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Heart, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { wishlistAPI } from "@/lib/api";
import { useAuthStore } from "@/store/auth-store";
import { useCartStore } from "@/store/cart-store";
import { formatPrice, getImageUrl } from "@/lib/utils";

export default function WishlistPage() {
  const { isAuthenticated } = useAuthStore();
  const { addItem } = useCartStore();
  const [wishlists, setWishlists] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) return;
    loadWishlists();
  }, []);

  async function loadWishlists() {
    try {
      const { data } = await wishlistAPI.list();
      setWishlists(data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }

  const handleAddToCart = async (productId: string) => {
    await addItem(productId);
  };

  if (!isAuthenticated()) {
    return (
      <div className="container-custom py-16 text-center space-y-4">
        <Heart className="h-16 w-16 mx-auto text-muted-foreground" />
        <p className="text-muted-foreground">Sign in to view your wishlist</p>
        <Link href="/auth/login"><Button>Sign In</Button></Link>
      </div>
    );
  }

  return (
    <div className="container-custom py-8">
      <h1 className="text-2xl font-bold mb-6">My Wishlist</h1>
      {loading ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <div key={i} className="aspect-square bg-secondary rounded-xl animate-pulse" />)}
        </div>
      ) : wishlists.length === 0 || wishlists.every((w: any) => w.items.length === 0) ? (
        <div className="text-center py-16 space-y-4">
          <Heart className="h-16 w-16 mx-auto text-muted-foreground" />
          <p className="text-muted-foreground">Your wishlist is empty</p>
          <Link href="/products"><Button>Browse Products</Button></Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {wishlists.flatMap((wishlist: any) => wishlist.items || []).map((item: any) => (
            <Card key={item.id} className="group overflow-hidden">
              <Link href={`/products/${item.product_slug}`} className="block aspect-square bg-secondary/30 overflow-hidden">
                <img src={getImageUrl(item.product_image)} alt={item.product_name} className="w-full h-full object-cover group-hover:scale-105 transition-transform" />
              </Link>
              <CardContent className="p-3 space-y-2">
                <Link href={`/products/${item.product_slug}`}>
                  <h3 className="font-medium text-sm line-clamp-1 hover:text-primary">{item.product_name}</h3>
                </Link>
                <p className="font-bold text-primary text-sm">{formatPrice(item.product_price)}</p>
                <div className="flex gap-2">
                  <Button size="sm" className="flex-1" onClick={() => handleAddToCart(item.product_id)}>Add to Cart</Button>
                  <Button size="sm" variant="ghost" onClick={async () => {
                    const wishlist = wishlists.find((w: any) => w.items.find((i: any) => i.id === item.id));
                    if (wishlist) {
                      await wishlistAPI.removeItem(wishlist.id, item.id);
                      await loadWishlists();
                    }
                  }}>
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
