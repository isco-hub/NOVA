import { create } from "zustand";
import { persist } from "zustand/middleware";
import { authAPI } from "@/lib/api";
import Cookies from "js-cookie";

interface User {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  avatar_url?: string;
  is_superuser: boolean;
}

interface AuthStore {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: any) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
  isAuthenticated: () => boolean;
  isAdmin: () => boolean;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      user: null,
      loading: false,

      login: async (email, password) => {
        set({ loading: true });
        try {
          const { data } = await authAPI.login({ email, password });
          if (data.tokens) {
            Cookies.set("access_token", data.tokens.access_token, { expires: 7 });
            Cookies.set("refresh_token", data.tokens.refresh_token, { expires: 30 });
          }
          if (data.user) {
            set({ user: data.user });
          }
        } finally {
          set({ loading: false });
        }
      },

      register: async (registerData) => {
        set({ loading: true });
        try {
          const { data } = await authAPI.register(registerData);
          if (data.tokens) {
            Cookies.set("access_token", data.tokens.access_token, { expires: 7 });
            Cookies.set("refresh_token", data.tokens.refresh_token, { expires: 30 });
          }
        } finally {
          set({ loading: false });
        }
      },

      logout: async () => {
        try {
          await authAPI.logout();
        } catch {
          // ignore
        }
        Cookies.remove("access_token");
        Cookies.remove("refresh_token");
        set({ user: null });
      },

      setUser: (user) => set({ user }),

      isAuthenticated: () => !!get().user,
      isAdmin: () => get().user?.is_superuser === true,
    }),
    { name: "nova-auth" }
  )
);
