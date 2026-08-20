"use client";
import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { useFormErrors } from "../../../../hooks/useFormErrors";
import { Alert } from "@/components/ui/alert";
import { Loading } from "@/components/ui/loading";
import { handleSubmit } from "../../../../utils/handleSubmit";

export default function RegisterPage() {
  const router = useRouter();
  const [confirmPassword, setConfirmPassword] = useState("");
  const [registered, setRegistered] = useState(false);
  const { setClientError } = useFormErrors();
  const [user, setUser] = useState({
    name: "",
    email: "",
    password: "",
    secondName: "",
    lastName: "",
    phone: "",
  });

  const dataForBackend = {
    first_name: user.name,
    last_name: user.lastName,
    email: user.email,
    password: user.password,
    phone: user.phone,
  };

  const { loading, submit } = useSubmitForm<typeof dataForBackend>({
    route: "/api/auth/register/",
    method: "POST",
    expectedStatus: 201,
    validate: () => {
      if (user.phone.length !== 10) return "El número de teléfono debe tener 10 dígitos";
      if (user.password.length < 8) return "La contraseña debe tener al menos 8 caracteres";
      if (confirmPassword !== user.password) return "Las contraseñas no coinciden";
      return null;
    },
    onSuccess: () => {
      setRegistered(true);
      const email = user.email;
      setUser({
        name: "",
        email: "",
        password: "",
        secondName: "",
        lastName: "",
        phone: "",
      });
      setConfirmPassword("");
      router.push(`/auth/verify?email=${encodeURIComponent(email)}`);
    },
  });

  return (
    <>
      <div className="w-full max-w-sm rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <header className="mb-6 text-center">
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Crear cuenta
          </h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Regístrate para comenzar
          </p>
        </header>

        <form className="space-y-4" onSubmit={handleSubmit(submit, dataForBackend)}>
          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Nombre
            <input
              type="text"
              name="name"
              value={user.name}
              onChange={(e) => setUser({ ...user, name: e.target.value })}
              placeholder="Tu nombre completo"
              autoComplete="name"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Apellido Paterno
            <input
              type="text"
              name="lastName"
              value={user.lastName}
              onChange={(r) => setUser({ ...user, lastName: r.target.value })}
              placeholder="Apellido paterno"
              autoComplete="lastName"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>
          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Número de teléfono
            <input
              type="text"
              inputMode="numeric"
              name="phone"
              maxLength={10}
              value={user.phone}
              onChange={(e) =>
                setUser({
                  ...user,
                  phone: e.target.value.replace(/\D/g, ""),
                })
              }
              placeholder="Dígita 10 números"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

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
              placeholder="••••••••"
              value={user.password}
              onChange={(e) => {
                setUser({ ...user, password: e.target.value });
                setClientError(null);
              }}
              autoComplete="new-password"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

          <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
            Confirmar contraseña
            <input
              type="password"
              name="confirmPassword"
              placeholder="••••••••"
              value={confirmPassword}
              onChange={(e) => {
                setConfirmPassword(e.target.value);
                setClientError(null);
              }}
              autoComplete="new-password"
              className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            {loading ? <Loading label="Registrando..." /> : "Registrarme"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
          ¿Ya tienes cuenta?{" "}
          <Link
            href="/auth/login"
            className="font-medium text-zinc-900 underline-offset-4 hover:underline dark:text-zinc-100"
          >
            Inicia sesión
          </Link>
        </p>
      </div>

      {registered && (
        <Alert
          type="success"
          message="Usuario registrado exitosamente"
          onClose={() => setRegistered(false)}
        />
      )}
    </>
  );
}
