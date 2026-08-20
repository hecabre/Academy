import { create } from "zustand";
import { FormErrorsState } from "../interfaces/formErrorsStore.interface";
/**
 * Mira papito, este estado global de zustand sirve para guardar los errores de los formularios.
 * Pueden ser del cliente o del servidor. Estos errores se limpian automáticamente después de un tiempo.
 * El tiempo de limpieza es de 6 segundos. y esta guardado en AUTO_CLEAR_MS
 */
const AUTO_CLEAR_MS = 6000;

// Fuera del store: son handles de setTimeout, no estado que deba
// disparar un re-render por sí mismo.
let clientErrorTimeout: ReturnType<typeof setTimeout> | null = null;
let serverErrorTimeout: ReturnType<typeof setTimeout> | null = null;

export const useFormErrorsStore = create<FormErrorsState>((set) => ({
  clientError: null,
  serverError: null,
  setClientError: (clientError: string | null) => {
    if (clientErrorTimeout) clearTimeout(clientErrorTimeout);
    set({ clientError });

    if (clientError) {
      clientErrorTimeout = setTimeout(() => {
        set({ clientError: null });
        clientErrorTimeout = null;
      }, AUTO_CLEAR_MS);
    }
  },
  setServerError: (serverError: unknown) => {
    if (serverErrorTimeout) clearTimeout(serverErrorTimeout);
    set({ serverError });

    if (serverError) {
      serverErrorTimeout = setTimeout(() => {
        set({ serverError: null });
        serverErrorTimeout = null;
      }, AUTO_CLEAR_MS);
    }
  },
  clearErrors: () => {
    if (clientErrorTimeout) {
      clearTimeout(clientErrorTimeout);
      clientErrorTimeout = null;
    }
    if (serverErrorTimeout) {
      clearTimeout(serverErrorTimeout);
      serverErrorTimeout = null;
    }
    set({ clientError: null, serverError: null });
  },
}));
