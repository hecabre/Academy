import { useApi } from "./useApi";
import { useFormErrors } from "./useFormErrors";
import { UseSubmitFormOptions } from "../interfaces/hooks.interface";

/** Centraliza el flujo repetido de los formularios de auth: valida en
 * cliente, limpia errores previos, llama al backend, y reporta éxito o
 * error del servidor a través del store de `useFormErrors`. */
export function useSubmitForm<TPayload, TResponse = unknown>({
  route,
  method,
  expectedStatus,
  validate,
  onSuccess,
}: UseSubmitFormOptions<TResponse>) {
  const { loading, fetchData } = useApi(route, method);
  const { setClientError, setServerError } = useFormErrors();

  async function submit(payload: TPayload) {
    const validationError = validate?.();
    if (validationError) {
      setClientError(validationError);
      return;
    }

    setClientError(null);
    setServerError(null);

    const response = await fetchData(payload);
    if (response.status === expectedStatus) {
      onSuccess(response.data as TResponse);
    } else if (response.error) {
      setServerError(response.error);
    }
  }

  return { submit, loading };
}
