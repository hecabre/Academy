import { create } from "zustand";
import { persist } from "zustand/middleware";
import { AuthState, AuthUser } from "../interfaces/authStore.interface";

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      isAuthenticated: false,
      login: (accessToken: string, refreshToken: string, user: AuthUser | null = null) => {
        set({ accessToken, refreshToken, user, isAuthenticated: true });
      },
      logout: () => {
        set({ accessToken: null, refreshToken: null, user: null, isAuthenticated: false });
      },
      setUSer: (user: AuthUser | null) => {
        set({ user });
      },
    }),
    { name: "auth-storage" },
  ),
);
