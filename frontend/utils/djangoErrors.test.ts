import { describe, expect, it } from "vitest";
import { translateErrorMessage, translateFieldLabel } from "./djangoErrors";

describe("translateErrorMessage", () => {
  it("traduce un mensaje exacto conocido", () => {
    expect(translateErrorMessage("This field is required.")).toBe(
      "Este campo es obligatorio.",
    );
  });

  it("traduce un mensaje con un número variable (contraseña corta)", () => {
    expect(
      translateErrorMessage(
        "This password is too short. It must contain at least 8 characters.",
      ),
    ).toBe("Esta contraseña es demasiado corta. Debe tener al menos 8 caracteres.");
  });

  it("traduce el mensaje de throttling con el tiempo capturado", () => {
    expect(
      translateErrorMessage("Request was throttled. Expected available in 42 seconds."),
    ).toBe("Se excedió el límite de solicitudes. Intenta de nuevo en 42 segundos.");
  });

  it("deja pasar sin cambios un mensaje que ya viene en español", () => {
    expect(translateErrorMessage("No existe una cuenta con ese correo.")).toBe(
      "No existe una cuenta con ese correo.",
    );
  });
});

describe("translateFieldLabel", () => {
  it("traduce una etiqueta conocida sin importar mayúsculas", () => {
    expect(translateFieldLabel("First_Name")).toBe("Nombre");
  });

  it("devuelve el campo tal cual si no se conoce", () => {
    expect(translateFieldLabel("campo_inventado")).toBe("campo_inventado");
  });
});
