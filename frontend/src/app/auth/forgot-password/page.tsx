"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { handleSubmit } from "../../../../utils/handleSubmit";
import { Loading } from "@/components/ui/loading";
import { Alert } from "@/components/ui/alert";

export default function ForgotPasswordPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [successfulResend, setSuccessfulResend] = useState(false);
  const { submit, loading } = useSubmitForm<{ email: string }>({
    route: "/api/auth/password-reset/",
    method: "POST",
    expectedStatus: 200,
    validate: () => {
      if (!email) return "El correo electrónico es obligatorio";
      return null;
    },
    onSuccess: () => {
      setSuccessfulResend(true);
      router.push(`/auth/reset-password?email=${encodeURIComponent(email)}`);
    },
  });

  return (
    <div className="w-full max-w-sm rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <header className="mb-6 text-center">
        <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
          Recupera tu contraseña
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
          Ingresa tu correo y te enviaremos un código para restablecerla
        </p>
      </header>

      <form
        className="space-y-4"
        onSubmit={handleSubmit(submit, { email })}
      >
        {successfulResend && <Alert type="success" onClose={() => setSuccessfulResend(false)} message="Código enviado correctamente" duration={3000} />}
        <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Correo electrónico
          <input
            type="email"
            name="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="tucorreo@ejemplo.com"
            autoComplete="email"
            className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
          />
        </label>

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          {loading ? <Loading label="Enviando..." /> : "Enviar código"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
        <Link
          href="/auth/login"
          className="font-medium text-zinc-900 underline-offset-4 hover:underline dark:text-zinc-100"
        >
          Volver a iniciar sesión
        </Link>
      </p>
    </div>
  );
}
