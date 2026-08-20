"use client"

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { useFormErrors } from "../../../../hooks/useFormErrors";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Loading } from "@/components/ui/loading";
import { useAuthStore } from "../../../../store/authStore";
import { LoginResponse } from "../../../../interfaces/hooks.interface";
import { handleSubmit } from "../../../../utils/handleSubmit";

export default function LoginPage() {
  const [user, setUser] = useState({ email: "", password: "" });
  const [loggedIn, setLoggedIn] = useState(false);
  const { setClientError } = useFormErrors();
  const login = useAuthStore((state) => state.login);
  const router = useRouter();
  const { submit, loading } = useSubmitForm<typeof user, LoginResponse>({
    route: "/api/auth/login/",
    method: "POST",
    expectedStatus: 200,
    validate: () => {
      if (!user.email) return "El correo electrónico es obligatorio";
      if (!user.password) return "La contraseña es obligatoria";
      return null;
    },
    onSuccess: (data) => {
      if (!data.user.is_verified) {
        setClientError("Debes verificar tu correo antes de iniciar sesión");
        return;
      }
      setLoggedIn(true);
      setUser({ email: "", password: "" });
      login(data.access, data.refresh, data.user);
cademy      router.replace("/profile/me");
    },
  });

  return (
    <>
      <div className="w-full max-w-sm rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <header className="mb-6 text-center">
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Iniciar sesión
          </h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Accede a tu cuenta para continuar
          </p>
        </header>

        <form className="space-y-4" onSubmit={handleSubmit(submit, user)}>
          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Correo electrónico
            <input
              type="email"
              name="email"
              value={user.email}
              onChange={(e) => setUser({ ...user, email: e.target.value })}
              placeholder="tucorreo@ejemplo.com"
              autoComplete="email"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Contraseña
            <input
              type="password"
              name="password"
              value={user.password}
              onChange={(e) => setUser({ ...user, password: e.target.value })}
              placeholder="••••••••"
              autoComplete="current-password"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            {loading ? <Loading label="Entrando..." /> : "Entrar"}
          </button>
        </form>
        <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
          Olvidaste tu contraseña?{" "}
          <Link
            href="/auth/forgot-password"
            className="font-medium text-zinc-900 underline-offset-4 hover:underline dark:text-zinc-100"
          >
            Recupera tu contraseña
          </Link>
        </p>
        <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
          ¿No tienes cuenta?{" "}
          <Link
            href="/auth/register"
            className="font-medium text-zinc-900 underline-offset-4 hover:underline dark:text-zinc-100"
          >
            Regístrate
          </Link>
        </p>
      </div>

      {loggedIn && (
        <Alert
          type="success"
          message="Inicio de sesión exitoso"
          onClose={() => setLoggedIn(false)}
        />
      )}
    </>
  );
}
