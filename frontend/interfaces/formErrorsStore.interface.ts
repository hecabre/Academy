export interface FormErrorsState {
  clientError: string | null;
  serverError: unknown;
  setClientError: (clientError: string | null) => void;
  setServerError: (serverError: unknown) => void;
  clearErrors: () => void;
}
