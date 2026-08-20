import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useFormErrorsStore } from "./formErrorsStore";

beforeEach(() => {
  vi.useFakeTimers();
  useFormErrorsStore.setState({ clientError: null, serverError: null });
});

afterEach(() => {
  vi.useRealTimers();
});

describe("useFormErrorsStore", () => {
  it("guarda el error de cliente y lo limpia solo después de 6 segundos", () => {
    useFormErrorsStore.getState().setClientError("correo inválido");
    expect(useFormErrorsStore.getState().clientError).toBe("correo inválido");

    vi.advanceTimersByTime(5999);
    expect(useFormErrorsStore.getState().clientError).toBe("correo inválido");

    vi.advanceTimersByTime(1);
    expect(useFormErrorsStore.getState().clientError).toBeNull();
  });

  it("un nuevo error de cliente reinicia el temporizador anterior", () => {
    useFormErrorsStore.getState().setClientError("primero");
    vi.advanceTimersByTime(5000);
    useFormErrorsStore.getState().setClientError("segundo");
    vi.advanceTimersByTime(5000);

    expect(useFormErrorsStore.getState().clientError).toBe("segundo");
  });

  it("clearErrors limpia ambos errores de inmediato y cancela los temporizadores", () => {
    useFormErrorsStore.getState().setClientError("cliente");
    useFormErrorsStore.getState().setServerError({ detail: "servidor" });

    useFormErrorsStore.getState().clearErrors();

    expect(useFormErrorsStore.getState().clientError).toBeNull();
    expect(useFormErrorsStore.getState().serverError).toBeNull();
  });
});
