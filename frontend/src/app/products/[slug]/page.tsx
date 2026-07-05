"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import { Heart, ShoppingCart, Share2, Star, ChevronRight, Minus, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { productsAPI, reviewsAPI, recommendationsAPI, wishlistAPI } from "@/lib/api";
import { useCartStore } from "@/store/cart-store";
import { useAuthStore } from "@/store/auth-store";
import { formatPrice, getImageUrl } from "@/lib/utils";

interface Product {
  id: string; name: string; slug: string; description: string; price: number;
  compare_price: number | null; quantity: number; sku: string | null;
  average_rating: number; review_count: number; sold_count: number;
  images: { id: string; url: string; alt_text: string | null; is_primary: boolean }[];
  variants: any[]; category: { id: string; name: string; slug: string } | null;
  brand: { id: string; name: string; slug: string } | null;
}

export default function ProductDetailPage() {
  const { slug } = useParams();
  const router = useRouter();
  const { addItem } = useCartStore();
  const { isAuthenticated } = useAuthStore();
  const [product, setProduct] = useState<Product | null>(null);
  const [relatedProducts, setRelatedProducts] = useState<Product[]>([]);
  const [reviews, setReviews] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedImage, setSelectedImage] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [reviewForm, setReviewForm] = useState({ rating: 5, title: "", content: "" });

  useEffect(() => {
    loadProduct();
  }, [slug]);

  async function loadProduct() {
    setLoading(true);
    try {
      const { data } = await productsAPI.get(slug as string);
      setProduct(data);
      setSelectedImage(0);
      const [relatedRes, reviewsRes] = await Promise.all([
        productsAPI.related(slug as string).catch(() => ({ data: [] })),
        reviewsAPI.list(data.id).catch(() => ({ data: { items: [] } })),
      ]);
      setRelatedProducts(relatedRes.data || []);
      setReviews(reviewsRes.data?.items || []);
    } catch {
      router.push("/products");
    } finally {
      setLoading(false);
    }
  }

  const handleAddToCart = async () => {
    if (!product) return;
    await addItem(product.id, quantity);
  };

  const handleAddToWishlist = async () => {
    if (!product || !isAuthenticated()) {
      router.push("/auth/login");
      return;
    }
    try {
      const wishlistsRes = await wishlistAPI.list();
      const wishlists = wishlistsRes.data || [];
      if (wishlists.length > 0) {
        await wishlistAPI.addItem(wishlists[0].id, product.id);
      }
    } catch (e) {
      console.error("Failed to add to wishlist", e);
    }
  };

  if (loading || !product) {
    return (
      <div className="container-custom py-8">
        <div className="grid md:grid-cols-2 gap-8 animate-pulse">
          <div className="aspect-square bg-secondary rounded-xl" />
          <div className="space-y-4">
            <div className="h-8 bg-secondary rounded w-3/4" />
            <div className="h-6 bg-secondary rounded w-1/4" />
            <div className="h-20 bg-secondary rounded" />
          </div>
        </div>
      </div>
    );
  }

  const discount = product.compare_price
    ? Math.round(((product.compare_price - product.price) / product.compare_price) * 100)
    : 0;

  return (
    <div className="container-custom py-8">
      {/* Breadcrumb */}
      <nav className="flex items-center gap-2 text-sm text-muted-foreground mb-6">
        <Link href="/" className="hover:text-primary">Home</Link>
        <ChevronRight className="h-4 w-4" />
        {product.category && (
          <>
            <Link href={`/categories/${product.category.slug}`} className="hover:text-primary">
              {product.category.name}
            </Link>
            <ChevronRight className="h-4 w-4" />
          </>
        )}
        <span className="text-foreground">{product.name}</span>
      </nav>

      <div className="grid md:grid-cols-2 gap-8 lg:gap-12">
        {/* Images */}
        <div className="space-y-4">
          <motion.div
            key={selectedImage}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="aspect-square rounded-xl bg-secondary/30 overflow-hidden"
          >
            {product.images[selectedImage] ? (
              <img
                src={getImageUrl(product.images[selectedImage].url)}
                alt={product.images[selectedImage].alt_text || product.name}
                className="w-full h-full object-cover"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-6xl">📦</div>
            )}
          </motion.div>
          {product.images.length > 1 && (
            <div className="flex gap-2 overflow-x-auto pb-2">
              {product.images.map((img, i) => (
                <button
                  key={img.id}
                  onClick={() => setSelectedImage(i)}
                  className={`w-20 h-20 rounded-lg overflow-hidden border-2 flex-shrink-0 transition-colors ${selectedImage === i ? "border-primary" : "border-transparent"}`}
                >
                  <img src={getImageUrl(img.url)} alt="" className="w-full h-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Product Info */}
        <div className="space-y-6">
          <div>
            {product.brand && (
              <p className="text-sm text-muted-foreground mb-1">{product.brand.name}</p>
            )}
            <h1 className="text-2xl md:text-3xl font-bold">{product.name}</h1>
            {product.sku && <p className="text-sm text-muted-foreground mt-1">SKU: {product.sku}</p>}
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1">
              {[1, 2, 3, 4, 5].map((star) => (
                <Star
                  key={star}
                  className={`h-4 w-4 ${star <= Math.round(product.average_rating) ? "fill-yellow-400 text-yellow-400" : "text-muted-foreground"}`}
                />
              ))}
            </div>
            <span className="text-sm text-muted-foreground">
              {product.average_rating.toFixed(1)} ({product.review_count} reviews)
            </span>
            <span className="text-sm text-muted-foreground">{product.sold_count} sold</span>
          </div>

          <div className="flex items-baseline gap-3">
            <span className="text-3xl font-bold text-primary">{formatPrice(product.price)}</span>
            {product.compare_price && (
              <>
                <span className="text-xl text-muted-foreground line-through">{formatPrice(product.compare_price)}</span>
                <span className="text-sm font-semibold text-destructive">-{discount}% OFF</span>
              </>
            )}
          </div>

          <p className="text-muted-foreground leading-relaxed">{product.description}</p>

          <div className="flex items-center gap-2">
            <span className="text-sm">Availability:</span>
            {product.quantity > 0 ? (
              <span className="text-sm font-medium text-green-600 dark:text-green-400">In Stock ({product.quantity})</span>
            ) : (
              <span className="text-sm font-medium text-destructive">Out of Stock</span>
            )}
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center border rounded-lg">
              <button
                onClick={() => setQuantity(Math.max(1, quantity - 1))}
                className="p-2 hover:bg-secondary transition-colors"
              >
                <Minus className="h-4 w-4" />
              </button>
              <span className="px-4 py-2 font-medium min-w-[3rem] text-center">{quantity}</span>
              <button
                onClick={() => setQuantity(Math.min(product.quantity, quantity + 1))}
                className="p-2 hover:bg-secondary transition-colors"
              >
                <Plus className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="flex gap-3">
            <Button size="lg" className="flex-1 gap-2" onClick={handleAddToCart} disabled={product.quantity === 0}>
              <ShoppingCart className="h-5 w-5" /> Add to Cart
            </Button>
            <Button variant="outline" size="lg" onClick={handleAddToWishlist}>
              <Heart className="h-5 w-5" />
            </Button>
            <Button variant="outline" size="lg">
              <Share2 className="h-5 w-5" />
            </Button>
          </div>
        </div>
      </div>

      {/* Reviews */}
      <section className="mt-16">
        <h2 className="text-2xl font-bold mb-6">Customer Reviews</h2>
        <div className="grid md:grid-cols-2 gap-8">
          <div className="space-y-4">
            {reviews.length === 0 ? (
              <p className="text-muted-foreground">No reviews yet. Be the first to review!</p>
            ) : (
              reviews.map((review) => (
                <Card key={review.id}>
                  <CardContent className="p-4 space-y-2">
                    <div className="flex items-center gap-2">
                      <div className="flex">
                        {[1, 2, 3, 4, 5].map((s) => (
                          <Star key={s} className={`h-4 w-4 ${s <= review.rating ? "fill-yellow-400 text-yellow-400" : "text-muted-foreground"}`} />
                        ))}
                      </div>
                      {review.is_verified && <span className="text-xs text-primary font-medium">Verified Purchase</span>}
                    </div>
                    {review.title && <h4 className="font-medium">{review.title}</h4>}
                    {review.content && <p className="text-sm text-muted-foreground">{review.content}</p>}
                    <p className="text-xs text-muted-foreground">{new Date(review.created_at).toLocaleDateString()}</p>
                  </CardContent>
                </Card>
              ))
            )}
          </div>

          {isAuthenticated() && (
            <Card>
              <CardContent className="p-6 space-y-4">
                <h3 className="font-semibold">Write a Review</h3>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button key={star} onClick={() => setReviewForm({ ...reviewForm, rating: star })}>
                      <Star className={`h-6 w-6 ${star <= reviewForm.rating ? "fill-yellow-400 text-yellow-400" : "text-muted-foreground"}`} />
                    </button>
                  ))}
                </div>
                <Input
                  placeholder="Review title"
                  value={reviewForm.title}
                  onChange={(e) => setReviewForm({ ...reviewForm, title: e.target.value })}
                />
                <textarea
                  placeholder="Write your review..."
                  value={reviewForm.content}
                  onChange={(e) => setReviewForm({ ...reviewForm, content: e.target.value })}
                  className="w-full rounded-lg border bg-background px-3 py-2 text-sm min-h-[100px] resize-y"
                />
                <Button onClick={async () => {
                  try {
                    await reviewsAPI.create({ product_id: product.id, ...reviewForm });
                    const reviewsRes = await reviewsAPI.list(product.id);
                    setReviews(reviewsRes.data?.items || []);
                    setReviewForm({ rating: 5, title: "", content: "" });
                  } catch (e) {
                    console.error("Failed to submit review", e);
                  }
                }}>
                  Submit Review
                </Button>
              </CardContent>
            </Card>
          )}
        </div>
      </section>

      {/* Related Products */}
      {relatedProducts.length > 0 && (
        <section className="mt-16">
          <h2 className="text-2xl font-bold mb-6">Related Products</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {relatedProducts.map((p) => (
              <Link key={p.id} href={`/products/${p.slug}`}>
                <Card className="group overflow-hidden hover:shadow-lg transition-all">
                  <div className="aspect-square bg-secondary/30 overflow-hidden">
                    {p.images?.[0] ? (
                      <img src={getImageUrl(p.images[0].url)} alt={p.name} className="w-full h-full object-cover group-hover:scale-105 transition-transform" loading="lazy" />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-4xl">📦</div>
                    )}
                  </div>
                  <CardContent className="p-3 space-y-1">
                    <h3 className="font-medium text-sm line-clamp-1">{p.name}</h3>
                    <span className="font-bold text-sm text-primary">{formatPrice(p.price)}</span>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
