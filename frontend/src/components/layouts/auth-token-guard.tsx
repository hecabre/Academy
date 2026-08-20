"use client";

import { useEffect } from "react";
import { useAuthStore } from "../../../store/authStore";
import { isTokenExpired } from "../../../utils/jwt";

/** Se monta una sola vez en el layout raíz: si el accessToken persistido
 * de una sesión anterior ya expiró, limpia el store antes de que
 * cualquier request lo mande como Authorization header (incluidas rutas
 * públicas como register/verify-email/resend-code, que no lo necesitan y
 * lo rechazan con 401 si viene inválido). */
export function AuthTokenGuard() {
  useEffect(() => {
    const { accessToken, logout } = useAuthStore.getState();
    if (accessToken && isTokenExpired(accessToken)) {
      logout();
    }
  }, []);

  return null;
}
