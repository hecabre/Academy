"use client"
import Link from "next/link";
import { useState } from "react"
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { handleSubmit } from "../../../../utils/handleSubmit";

export default function ResetPasswordPage() {
  const router = useRouter();
  const [resendCode, setResendCode] = useState(false);
  const [onSuccess, setOnSuccess] = useState(false);
  const [user, setUser] = useState({
    email: "",
    code: "",
    newPassword: "",
    confirmPassword: "",
  })
  const dataForBackend = {
    email: user.email,
    code: user.code,
    new_password: user.newPassword,
  };
  // Formulario normal
  const { submit, loading } = useSubmitForm<typeof dataForBackend>({
    route: "/api/auth/password-reset/confirm/",
    method: "POST",
    expectedStatus: 200,
    validate: () => {
      if (!user.email) return "El correo electrónico es requerido";
      if (!user.code) return "El código es requerido";
      if (!user.newPassword) return "La contraseña es requerida";
      if (user.newPassword !== user.confirmPassword) return "Las contraseñas no coinciden";
      if(user.newPassword.length < 8) return "La contraseña debe tener al menos 8 caracteres";
      return null;
    },
    onSuccess: () => {
      setOnSuccess(true);
      router.push("/auth/login");
    }
  });

  // Formulario de reenviar codigo
  const { submit: submitResendCode, loading: loadingResendCode } = useSubmitForm<{ email: string }>({
    route: "/api/auth/password-reset",
    method: "POST",
    expectedStatus: 200,
    onSuccess: () => {
      setResendCode(true);
    }
  })
  return (
    <div className="w-full max-w-sm rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <header className="mb-6 text-center">
        <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
          Restablece tu contraseña
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
          Ingresa el código que te enviamos por correo y tu nueva contraseña
        </p>
      </header>

      <form className="space-y-4" onSubmit={handleSubmit(submit, dataForBackend)}>
        {resendCode && <Alert type="success" message="Código reenviado correctamente" onClose={() => setResendCode(false)} duration={3000} />}
        {onSuccess && <Alert type="success" message="Contraseña restablecida correctamente" onClose={() => setOnSuccess(false)} duration={3000} />}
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
          Código de verificación
          <input
            type="text"
            inputMode="numeric"
            name="code"
            maxLength={6}
            value={user.code}
            onChange={(e) => setUser({ ...user, code: e.target.value.replace(/\D/g, "") })}
            placeholder="123456"
            className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-center text-sm tracking-[0.5em] text-zinc-900 placeholder:tracking-normal placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
          />
        </label>

        <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Nueva contraseña
          <input
            type="password"
            name="newPassword"
            placeholder="••••••••"
            value={user.newPassword}
            onChange={(e) => setUser({ ...user, newPassword: e.target.value })}
            autoComplete="new-password"
            className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
          />
        </label>

        <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Confirmar nueva contraseña
          <input
            type="password"
            name="confirmPassword"
            placeholder="••••••••"
            value={user.confirmPassword}
            onChange={(e) => setUser({ ...user, confirmPassword: e.target.value })}
            autoComplete="new-password"
            className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
          />
        </label>

        <button
          disabled={loading}
          type="submit"
          className="w-full rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          Restablecer contraseña
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
        ¿No recibiste el código?{" "}
        <button
          type="button"
          disabled={loadingResendCode}
          onClick={() => submitResendCode({ email: user.email })}
          className="font-medium text-zinc-900 underline-offset-4 hover:underline dark:text-zinc-100"
        >
          Reenviar código
        </button>
      </p>

      <p className="mt-2 text-center text-sm text-zinc-500 dark:text-zinc-400">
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
