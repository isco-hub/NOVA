"use client";

import { Suspense, useEffect, useState, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Search, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { searchAPI } from "@/lib/api";
import { formatPrice, getImageUrl } from "@/lib/utils";

export default function SearchPageWrapper() {
  return <Suspense fallback={<div className="container-custom py-8"><div className="h-96 animate-pulse bg-secondary rounded-xl" /></div>}><SearchPage /></Suspense>;
}

function SearchPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const query = searchParams.get("q") || "";
  const [searchQuery, setSearchQuery] = useState(query);
  const [results, setResults] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);

  const doSearch = useCallback(async (q: string) => {
    setLoading(true);
    try {
      const { data } = await searchAPI.search({ q, page_size: 40 });
      setResults(data.items || []);
      setTotal(data.total || 0);
    } catch {
      console.error("Search failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (query) {
      setSearchQuery(query);
      doSearch(query);
    }
  }, [query]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/search?q=${encodeURIComponent(searchQuery)}`);
    }
  };

  return (
    <div className="container-custom py-8">
      <form onSubmit={handleSubmit} className="mb-8">
        <div className="relative max-w-2xl mx-auto">
          <Search className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search products..."
            className="pl-12 h-14 text-lg"
          />
        </div>
      </form>

      {query && (
        <p className="text-sm text-muted-foreground mb-6">
          {loading ? "Searching..." : `${total} results for "${query}"`}
        </p>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : results.length > 0 ? (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {results.map((product) => (
            <Link key={product.id} href={`/products/${product.slug}`}>
              <Card className="group overflow-hidden hover:shadow-lg transition-all">
                <div className="aspect-square bg-secondary/30 overflow-hidden">
                  {product.images?.[0] ? (
                    <img
                      src={getImageUrl(product.images.find((i: any) => i.is_primary)?.url || product.images[0].url)}
                      alt={product.name}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                      loading="lazy"
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-4xl">📦</div>
                  )}
                </div>
                <CardContent className="p-3 space-y-1">
                  <h3 className="font-medium text-sm line-clamp-1">{product.name}</h3>
                  <span className="font-bold text-primary text-sm">{formatPrice(product.price)}</span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      ) : query ? (
        <div className="text-center py-16 text-muted-foreground">
          <p className="text-lg">No products found for "{query}"</p>
          <p className="text-sm mt-2">Try different keywords or browse categories</p>
        </div>
      ) : null}
    </div>
  );
}
