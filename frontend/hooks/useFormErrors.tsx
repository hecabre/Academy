import { useFormErrorsStore } from "../store/formErrorsStore";

export function useFormErrors() {
  const clientError = useFormErrorsStore((state) => state.clientError);
  const setClientError = useFormErrorsStore((state) => state.setClientError);
  const serverError = useFormErrorsStore((state) => state.serverError);
  const setServerError = useFormErrorsStore((state) => state.setServerError);
  const clearErrors = useFormErrorsStore((state) => state.clearErrors);

  return { clientError, setClientError, serverError, setServerError, clearErrors };
}
