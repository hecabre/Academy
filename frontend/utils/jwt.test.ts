import { describe, expect, it } from "vitest";
import { isTokenExpired } from "./jwt";

function makeToken(payload: Record<string, unknown>): string {
  const base64 = (obj: unknown) =>
    btoa(JSON.stringify(obj)).replace(/\+/g, "-").replace(/\//g, "_");
  return `${base64({ alg: "HS256" })}.${base64(payload)}.signature`;
}

describe("isTokenExpired", () => {
  it("devuelve false para un token cuyo exp todavía no pasó", () => {
    const token = makeToken({ exp: Math.floor(Date.now() / 1000) + 3600 });
    expect(isTokenExpired(token)).toBe(false);
  });

  it("devuelve true para un token cuyo exp ya pasó", () => {
    const token = makeToken({ exp: Math.floor(Date.now() / 1000) - 3600 });
    expect(isTokenExpired(token)).toBe(true);
  });

  it("devuelve true si el payload no trae exp", () => {
    const token = makeToken({ sub: "1" });
    expect(isTokenExpired(token)).toBe(true);
  });

  it("devuelve true para un token malformado", () => {
    expect(isTokenExpired("esto-no-es-un-jwt")).toBe(true);
  });
});
