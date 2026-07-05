import axios from "axios";
import Cookies from "js-cookie";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = Cookies.get("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const isAuthEndpoint = error.config?.url?.startsWith("/auth/");
      if (!isAuthEndpoint) {
        const refreshToken = Cookies.get("refresh_token");
        if (refreshToken) {
          try {
            const { data } = await axios.post(
              `${api.defaults.baseURL}/auth/refresh`,
              { refresh_token: refreshToken }
            );
            Cookies.set("access_token", data.access_token, { expires: 7 });
            Cookies.set("refresh_token", data.refresh_token, { expires: 30 });
            error.config.headers.Authorization = `Bearer ${data.access_token}`;
            return api(error.config);
          } catch {
            Cookies.remove("access_token");
            Cookies.remove("refresh_token");
            if (typeof window !== "undefined") {
              window.location.href = "/auth/login";
            }
          }
        } else {
          if (typeof window !== "undefined") {
            window.location.href = "/auth/login";
          }
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;

export const authAPI = {
  register: (data: any) => api.post("/auth/register", data),
  login: (data: any) => api.post("/auth/login", data),
  logout: () => api.post("/auth/logout"),
  refresh: (refresh_token: string) => api.post("/auth/refresh", { refresh_token }),
  verifyEmail: (token: string) => api.post("/auth/verify-email", { token }),
  forgotPassword: (email: string) => api.post("/auth/forgot-password", { email }),
  resetPassword: (token: string, password: string) =>
    api.post("/auth/reset-password", { token, password }),
  getSessions: () => api.get("/auth/sessions"),
  revokeSession: (id: string) => api.delete(`/auth/sessions/${id}`),
  getLoginHistory: () => api.get("/auth/login-history"),
  setupMFA: () => api.post("/auth/mfa/setup"),
  verifyMFA: (token: string) => api.post("/auth/mfa/verify", { token }),
  disableMFA: (token: string) => api.post("/auth/mfa/disable", { token }),
};

export const productsAPI = {
  list: (params?: any) => api.get("/products", { params }),
  get: (slug: string) => api.get(`/products/${slug}`),
  create: (data: any) => api.post("/products", data),
  update: (id: string, data: any) => api.put(`/products/${id}`, data),
  delete: (id: string) => api.delete(`/products/${id}`),
  related: (slug: string) => api.get(`/products/${slug}/related`),
};

export const categoriesAPI = {
  list: () => api.get("/categories"),
  get: (slug: string) => api.get(`/categories/${slug}`),
  create: (data: any) => api.post("/categories", data),
  update: (id: string, data: any) => api.put(`/categories/${id}`, data),
  delete: (id: string) => api.delete(`/categories/${id}`),
};

export const cartAPI = {
  get: () => api.get("/cart"),
  addItem: (data: any) => api.post("/cart/items", data),
  updateItem: (id: string, data: any) => api.put(`/cart/items/${id}`, data),
  removeItem: (id: string) => api.delete(`/cart/items/${id}`),
  clear: () => api.delete("/cart"),
};

export const ordersAPI = {
  list: (params?: any) => api.get("/orders", { params }),
  create: (data: any) => api.post("/orders", data),
  get: (id: string) => api.get(`/orders/${id}`),
  cancel: (id: string) => api.put(`/orders/${id}/cancel`),
};

export const paymentsAPI = {
  createIntent: (data: any) => api.post("/payments/create-intent", data),
  confirm: (data: any) => api.post("/payments/confirm", data),
  getMethods: () => api.get("/payments/methods"),
  refund: (data: any) => api.post("/payments/refund", data),
};

export const reviewsAPI = {
  list: (productId: string, params?: any) =>
    api.get(`/reviews/product/${productId}`, { params }),
  create: (data: any) => api.post("/reviews", data),
  update: (id: string, data: any) => api.put(`/reviews/${id}`, data),
  delete: (id: string) => api.delete(`/reviews/${id}`),
  approve: (id: string, is_approved: boolean) =>
    api.put(`/reviews/${id}/approve`, { is_approved }),
};

export const wishlistAPI = {
  list: () => api.get("/wishlist"),
  create: (data: any) => api.post("/wishlist", data),
  addItem: (wishlistId: string, productId: string) =>
    api.post(`/wishlist/${wishlistId}/items`, { product_id: productId }),
  removeItem: (wishlistId: string, itemId: string) =>
    api.delete(`/wishlist/${wishlistId}/items/${itemId}`),
  delete: (id: string) => api.delete(`/wishlist/${id}`),
};

export const searchAPI = {
  search: (params: any) => api.get("/search", { params }),
  suggest: (q: string) => api.get("/search/suggest", { params: { q } }),
};

export const addressesAPI = {
  list: () => api.get("/addresses"),
  create: (data: any) => api.post("/addresses", data),
  update: (id: string, data: any) => api.put(`/addresses/${id}`, data),
  delete: (id: string) => api.delete(`/addresses/${id}`),
  setDefault: (id: string) => api.put(`/addresses/${id}/default`),
};

export const notificationsAPI = {
  list: (params?: any) => api.get("/notifications", { params }),
  markRead: (id: string) => api.put(`/notifications/${id}/read`),
  markAllRead: () => api.put("/notifications/read-all"),
  getUnreadCount: () => api.get("/notifications/unread-count"),
  delete: (id: string) => api.delete(`/notifications/${id}`),
};

export const adminAPI = {
  dashboard: () => api.get("/admin/dashboard/stats"),
  revenue: () => api.get("/admin/dashboard/revenue"),
  ordersSummary: () => api.get("/admin/dashboard/orders-summary"),
  topProducts: () => api.get("/admin/dashboard/top-products"),
  recentOrders: () => api.get("/admin/dashboard/recent-orders"),
  salesAnalytics: () => api.get("/admin/analytics/sales"),
  inventoryAnalytics: () => api.get("/admin/analytics/inventory"),
  listUsers: (params?: any) => api.get("/users", { params }),
  getUser: (id: string) => api.get(`/users/${id}`),
  updateUserStatus: (id: string, is_active: boolean) =>
    api.put(`/users/${id}/status`, { is_active }),
};

export const recommendationsAPI = {
  personalized: () => api.get("/recommendations/personalized"),
  trending: () => api.get("/recommendations/trending"),
  similar: (productId: string) =>
    api.get(`/recommendations/similar/${productId}`),
  frequentlyBought: () => api.get("/recommendations/frequently-bought"),
};
