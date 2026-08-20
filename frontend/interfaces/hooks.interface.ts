import { AuthUser } from "./authStore.interface";

export interface FetchResult {
  status: number;
  data?: unknown;
  error?: unknown;
}

export interface UseSubmitFormOptions<TResponse> {
  route: string;
  method: "GET" | "POST" | "PUT" | "DELETE" | "PATCH";
  /** Status HTTP que cuenta como éxito (200 para login, 201 para registro, etc.). */
  expectedStatus: number;
  /** Validación del lado del cliente. Devuelve el mensaje de error a
   * mostrar, o `null` si todo está bien. */
  validate?: () => string | null;
  /** Se ejecuta cuando la respuesta trae `expectedStatus`. */
  onSuccess: (data: TResponse) => void;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: AuthUser;
}
