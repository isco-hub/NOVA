"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Sparkles, Zap, Shield, Truck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { productsAPI, categoriesAPI, recommendationsAPI } from "@/lib/api";
import { formatPrice, getImageUrl } from "@/lib/utils";

interface Product {
  id: string;
  name: string;
  slug: string;
  price: number;
  compare_price: number | null;
  images: { url: string; alt_text: string | null; is_primary: boolean }[];
  average_rating: number;
  review_count: number;
  is_featured: boolean;
}

interface Category {
  id: string;
  name: string;
  slug: string;
  image_url: string | null;
  icon: string | null;
  children: Category[];
}

export default function HomePage() {
  const [featuredProducts, setFeaturedProducts] = useState<Product[]>([]);
  const [trendingProducts, setTrendingProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [productsRes, trendingRes, categoriesRes] = await Promise.all([
          productsAPI.list({ is_featured: true, page_size: 8 }),
          recommendationsAPI.trending(),
          categoriesAPI.list(),
        ]);
        setFeaturedProducts(productsRes.data.items || []);
        setTrendingProducts(trendingRes.data || []);
        setCategories(categoriesRes.data || []);
      } catch (e) {
        console.error("Failed to load homepage data", e);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const features = [
    { icon: Sparkles, title: "AI Recommendations", description: "Personalized product suggestions powered by AI" },
    { icon: Zap, title: "Lightning Fast", description: "Optimized performance with instant search results" },
    { icon: Shield, title: "Secure Checkout", description: "Enterprise-grade security for your transactions" },
    { icon: Truck, title: "Free Shipping", description: "Free shipping on orders over $50" },
  ];

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-primary/5 via-background to-background">
        <div className="container-custom py-20 md:py-32">
          <div className="grid md:grid-cols-2 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
              className="space-y-6"
            >
              <div className="inline-flex items-center gap-2 rounded-full bg-primary/10 px-4 py-1.5 text-sm font-medium text-primary">
                <Sparkles className="h-4 w-4" />
                AI-Powered Shopping Experience
              </div>
              <h1 className="font-display text-4xl md:text-6xl font-bold tracking-tight">
                Discover Products{" "}
                <span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
                  Tailored for You
                </span>
              </h1>
              <p className="text-lg text-muted-foreground max-w-lg">
                Experience the future of online shopping with AI-powered recommendations, 
                intelligent search, and a seamless checkout experience.
              </p>
              <div className="flex gap-4">
                <Link href="/products">
                  <Button size="lg" className="gap-2">
                    Shop Now <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link href="/categories">
                  <Button variant="outline" size="lg">Browse Categories</Button>
                </Link>
              </div>
            </motion.div>
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.6, delay: 0.2 }}
              className="hidden md:block relative"
            >
              <div className="aspect-square rounded-2xl bg-gradient-to-br from-primary/20 to-accent/20 p-8">
                <div className="w-full h-full rounded-xl bg-background/50 backdrop-blur flex items-center justify-center">
                  <div className="text-center space-y-4">
                    <div className="text-8xl">🎯</div>
                    <p className="text-xl font-semibold">Smart Shopping Starts Here</p>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="container-custom py-16">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          {features.map((feature, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="text-center space-y-3 p-6 rounded-xl bg-secondary/30"
            >
              <div className="mx-auto w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center">
                <feature.icon className="h-6 w-6 text-primary" />
              </div>
              <h3 className="font-semibold">{feature.title}</h3>
              <p className="text-sm text-muted-foreground">{feature.description}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Categories */}
      {categories.length > 0 && (
        <section className="container-custom py-16">
          <div className="flex items-center justify-between mb-8">
            <h2 className="font-display text-2xl md:text-3xl font-bold">Shop by Category</h2>
            <Link href="/categories" className="text-primary text-sm font-medium hover:underline">
              View All <ArrowRight className="inline h-4 w-4" />
            </Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {categories.slice(0, 4).map((cat) => (
              <Link key={cat.id} href={`/categories/${cat.slug}`}>
                <Card className="group hover:shadow-lg transition-all duration-300">
                  <CardContent className="p-6 text-center">
                    <div className="text-4xl mb-3">{cat.icon || "📦"}</div>
                    <h3 className="font-semibold group-hover:text-primary transition-colors">{cat.name}</h3>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Featured Products */}
      <section className="container-custom py-16">
        <div className="flex items-center justify-between mb-8">
          <h2 className="font-display text-2xl md:text-3xl font-bold">Featured Products</h2>
          <Link href="/products" className="text-primary text-sm font-medium hover:underline">
            View All <ArrowRight className="inline h-4 w-4" />
          </Link>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {(loading ? Array(4).fill(null) : featuredProducts).map((product: Product | null, i: number) => (
            <ProductCard key={product?.id || i} product={product} loading={loading} />
          ))}
        </div>
      </section>

      {/* Trending Products */}
      {trendingProducts.length > 0 && (
        <section className="bg-secondary/20 py-16">
          <div className="container-custom">
            <div className="flex items-center justify-between mb-8">
              <h2 className="font-display text-2xl md:text-3xl font-bold">Trending Now</h2>
              <Link href="/search?sort_by=sold_count&sort_order=desc" className="text-primary text-sm font-medium hover:underline">
                View All <ArrowRight className="inline h-4 w-4" />
              </Link>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {trendingProducts.slice(0, 4).map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function ProductCard({ product, loading }: { product: Product | null; loading?: boolean }) {
  if (loading || !product) {
    return (
      <Card className="animate-pulse">
        <div className="aspect-square bg-secondary rounded-t-xl" />
        <CardContent className="p-4 space-y-2">
          <div className="h-4 bg-secondary rounded w-3/4" />
          <div className="h-4 bg-secondary rounded w-1/2" />
        </CardContent>
      </Card>
    );
  }

  const imageUrl = product.images?.find((img) => img.is_primary)?.url || product.images?.[0]?.url;
  const discount = product.compare_price
    ? Math.round(((product.compare_price - product.price) / product.compare_price) * 100)
    : 0;

  return (
    <Link href={`/products/${product.slug}`}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        <Card className="group overflow-hidden hover:shadow-lg transition-all duration-300">
          <div className="relative aspect-square bg-secondary/30 overflow-hidden">
            {imageUrl && (
              <img
                src={getImageUrl(imageUrl)}
                alt={product.name}
                className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                loading="lazy"
              />
            )}
            {discount > 0 && (
              <span className="absolute top-2 left-2 bg-destructive text-destructive-foreground text-xs font-bold px-2 py-1 rounded">
                -{discount}%
              </span>
            )}
            {!imageUrl && (
              <div className="w-full h-full flex items-center justify-center text-4xl">📦</div>
            )}
          </div>
          <CardContent className="p-3 space-y-1">
            <h3 className="font-medium text-sm line-clamp-1 group-hover:text-primary transition-colors">
              {product.name}
            </h3>
            <div className="flex items-center gap-2">
              <span className="font-bold text-primary">{formatPrice(product.price)}</span>
              {product.compare_price && (
                <span className="text-sm text-muted-foreground line-through">
                  {formatPrice(product.compare_price)}
                </span>
              )}
            </div>
            {product.average_rating > 0 && (
              <div className="flex items-center gap-1 text-xs text-muted-foreground">
                <span className="text-yellow-500">★</span>
                {product.average_rating.toFixed(1)} ({product.review_count})
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </Link>
  );
}
