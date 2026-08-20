import { MeResponse } from "./me.interface";

/** Perfil del usuario autenticado (mismo shape que GET /api/auth/me/). */
export type AuthUser = MeResponse;

export interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  user: AuthUser | null
  isAuthenticated: boolean
  // Funciones de autenticación
  login: (accessToken: string, refreshToken: string, user?: AuthUser | null) => void
  logout: () => void
  setUSer: (user:AuthUser | null) => void
}
