import { describe, expect, it, vi } from "vitest";
import { FormEvent } from "react";
import { handleSubmit } from "./handleSubmit";

describe("handleSubmit", () => {
  it("previene el reload de la página y llama al callback con el payload", () => {
    const callback = vi.fn();
    const payload = { email: "a@b.com" };
    const preventDefault = vi.fn();

    const handler = handleSubmit(callback, payload);
    handler({ preventDefault } as unknown as FormEvent);

    expect(preventDefault).toHaveBeenCalledOnce();
    expect(callback).toHaveBeenCalledWith(payload);
  });
});
