import { beforeEach, describe, expect, it } from "vitest";
import { useAuthStore } from "./authStore";
import { AuthUser } from "../interfaces/authStore.interface";

const user: AuthUser = {
  id: 1,
  email: "a@b.com",
  first_name: "A",
  last_name: "B",
  phone: "5555555555",
  is_verified: true,
  is_staff: false,
  date_joined: "2026-08-13T00:00:00Z",
  timezone: "America/Mexico_City",
};

beforeEach(() => {
  useAuthStore.setState({
    accessToken: null,
    refreshToken: null,
    user: null,
    isAuthenticated: false,
  });
});

describe("useAuthStore", () => {
  it("login guarda los tokens, el usuario y marca isAuthenticated", () => {
    useAuthStore.getState().login("access-token", "refresh-token", user);

    const state = useAuthStore.getState();
    expect(state.accessToken).toBe("access-token");
    expect(state.refreshToken).toBe("refresh-token");
    expect(state.user).toEqual(user);
    expect(state.isAuthenticated).toBe(true);
  });

  it("logout limpia tokens y usuario", () => {
    useAuthStore.getState().login("access-token", "refresh-token", user);
    useAuthStore.getState().logout();

    const state = useAuthStore.getState();
    expect(state.accessToken).toBeNull();
    expect(state.refreshToken).toBeNull();
    expect(state.user).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });

  it("setUSer actualiza el usuario sin tocar los tokens", () => {
    useAuthStore.getState().login("access-token", "refresh-token", null);
    useAuthStore.getState().setUSer(user);

    const state = useAuthStore.getState();
    expect(state.user).toEqual(user);
    expect(state.accessToken).toBe("access-token");
  });
});
