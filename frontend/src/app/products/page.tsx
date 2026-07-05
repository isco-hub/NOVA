"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import { Filter, Grid3X3, List, ChevronDown } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { productsAPI } from "@/lib/api";
import { formatPrice, getImageUrl } from "@/lib/utils";

interface Product {
  id: string; name: string; slug: string; price: number;
  compare_price: number | null; images: any[]; average_rating: number;
  review_count: number; category?: { name: string; slug: string };
}

export default function ProductsPageWrapper() {
  return <Suspense fallback={<div className="container-custom py-8"><div className="h-96 animate-pulse bg-secondary rounded-xl" /></div>}><ProductsPage /></Suspense>;
}

function ProductsPage() {
  const searchParams = useSearchParams();
  const [products, setProducts] = useState<Product[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState("desc");
  const pageSize = 20;

  useEffect(() => {
    loadProducts();
  }, [page, sortBy, sortOrder, searchParams]);

  async function loadProducts() {
    setLoading(true);
    try {
      const params: any = { page, page_size: pageSize, sort_by: sortBy, sort_order: sortOrder };
      const cat = searchParams.get("category");
      if (cat) params.category = cat;
      const search = searchParams.get("q");
      if (search) params.search = search;
      const { data } = await productsAPI.list(params);
      setProducts(data.items || []);
      setTotal(data.total || 0);
    } catch (e) {
      console.error("Failed to load products", e);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container-custom py-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Products</h1>
          <p className="text-sm text-muted-foreground">{total} products found</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={`${sortBy}-${sortOrder}`}
            onChange={(e) => {
              const [by, order] = e.target.value.split("-");
              setSortBy(by);
              setSortOrder(order);
            }}
            className="rounded-lg border bg-background px-3 py-2 text-sm"
          >
            <option value="created_at-desc">Newest</option>
            <option value="price-asc">Price: Low to High</option>
            <option value="price-desc">Price: High to Low</option>
            <option value="sold_count-desc">Best Selling</option>
            <option value="average_rating-desc">Highest Rated</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {(loading ? Array(10).fill(null) : products).map((product: Product | null, i) => (
          loading || !product ? (
            <Card key={i} className="animate-pulse">
              <div className="aspect-square bg-secondary rounded-t-xl" />
              <CardContent className="p-3 space-y-2">
                <div className="h-3 bg-secondary rounded w-3/4" />
                <div className="h-3 bg-secondary rounded w-1/2" />
              </CardContent>
            </Card>
          ) : (
            <Link key={product.id} href={`/products/${product.slug}`}>
              <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }}>
                <Card className="group overflow-hidden hover:shadow-lg transition-all">
                  <div className="aspect-square bg-secondary/30 overflow-hidden">
                    {product.images?.[0] ? (
                      <img
                        src={getImageUrl(product.images.find((i: any) => i.is_primary)?.url || product.images[0].url)}
                        alt={product.name}
                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                        loading="lazy"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-4xl">📦</div>
                    )}
                  </div>
                  <CardContent className="p-3 space-y-1">
                    {product.category && (
                      <p className="text-xs text-muted-foreground">{product.category.name}</p>
                    )}
                    <h3 className="font-medium text-sm line-clamp-1">{product.name}</h3>
                    <span className="font-bold text-primary">{formatPrice(product.price)}</span>
                    {product.average_rating > 0 && (
                      <p className="text-xs text-muted-foreground">
                        ★ {product.average_rating.toFixed(1)} ({product.review_count})
                      </p>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            </Link>
          )
        ))}
      </div>

      {total > pageSize && (
        <div className="flex justify-center gap-2 mt-8">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Previous
          </Button>
          <span className="flex items-center px-4 text-sm">
            Page {page} of {Math.ceil(total / pageSize)}
          </span>
          <Button variant="outline" disabled={page >= Math.ceil(total / pageSize)} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
