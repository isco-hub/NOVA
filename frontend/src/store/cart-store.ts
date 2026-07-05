import { create } from "zustand";
import { persist } from "zustand/middleware";
import { cartAPI } from "@/lib/api";

interface CartItem {
  id: string;
  product_id: string;
  product_name: string;
  product_slug: string;
  product_image: string;
  price: number;
  quantity: number;
  variant_id?: string;
}

interface CartStore {
  items: CartItem[];
  loading: boolean;
  fetchCart: () => Promise<void>;
  addItem: (productId: string, quantity?: number, variantId?: string) => Promise<void>;
  updateItem: (itemId: string, quantity: number) => Promise<void>;
  removeItem: (itemId: string) => Promise<void>;
  clearCart: () => Promise<void>;
  getItemCount: () => number;
  getSubtotal: () => number;
}

export const useCartStore = create<CartStore>()(
  persist(
    (set, get) => ({
      items: [],
      loading: false,

      fetchCart: async () => {
        set({ loading: true });
        try {
          const { data } = await cartAPI.get();
          set({
            items: data.items.map((item: any) => ({
              id: item.id,
              product_id: item.product_id,
              product_name: item.product_name || "",
              product_slug: item.product_slug || "",
              product_image: item.product_image || "/placeholder.svg",
              price: parseFloat(item.price),
              quantity: item.quantity,
              variant_id: item.variant_id,
            })),
          });
        } catch {
          console.error("Failed to fetch cart");
        } finally {
          set({ loading: false });
        }
      },

      addItem: async (productId, quantity = 1, variantId) => {
        try {
          await cartAPI.addItem({ product_id: productId, quantity, variant_id: variantId });
          await get().fetchCart();
        } catch (e) {
          console.error("Failed to add item", e);
        }
      },

      updateItem: async (itemId, quantity) => {
        try {
          await cartAPI.updateItem(itemId, { quantity });
          await get().fetchCart();
        } catch (e) {
          console.error("Failed to update item", e);
        }
      },

      removeItem: async (itemId) => {
        try {
          await cartAPI.removeItem(itemId);
          await get().fetchCart();
        } catch (e) {
          console.error("Failed to remove item", e);
        }
      },

      clearCart: async () => {
        try {
          await cartAPI.clear();
          set({ items: [] });
        } catch (e) {
          console.error("Failed to clear cart", e);
        }
      },

      getItemCount: () => get().items.reduce((total, item) => total + item.quantity, 0),
      getSubtotal: () => get().items.reduce((total, item) => total + item.price * item.quantity, 0),
    }),
    { name: "nova-cart" }
  )
);
