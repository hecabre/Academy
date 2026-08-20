"use client"
import Link from "next/link";
import { Suspense, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation";
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { Loading } from "@/components/ui/loading";
import { handleSubmit } from "../../../../utils/handleSubmit";
import { Alert } from "@/components/ui/alert";

export default function VerifyPage() {
  return (
    <Suspense>
      <VerifyForm />
    </Suspense>
  );
}

function VerifyForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [codeResent, setCodeResent] = useState<boolean>(false);
  const [userData, setUserData] = useState<{email: string, code: string}>({
    email: searchParams.get("email") ?? "",
    code: "",
  })
  const [sucessfullCode, setSucessfullCode] = useState<boolean>(false);

  const { submit, loading } = useSubmitForm({
    route: "/api/auth/verify-email/",
    method: "POST",
    expectedStatus: 200,
    validate: () => {
      if(!userData.email) return "El correo electrónico es requerido"
      if(!userData.code) return "El código es requerido"
      if (userData.code.length !== 6) return "El código debe tener 6 dígitos"
      if(userData.code && !/^\d{6}$/.test(userData.code)) return "El código debe ser numérico"
      return null
    },
    onSuccess: () => {
      setSucessfullCode(true)
      setTimeout(() => router.push("/auth/login"), 1000);
    },
  })
  const { submit: resendCode, loading: resending } = useSubmitForm<{ email: string }>({
    route: "/api/auth/resend-code/",
    method: "POST",
    expectedStatus: 200,
    validate: () => {
      if (!userData.email) return "Ingresa tu correo electrónico";
      return null;
    },
    onSuccess: () => {
      setCodeResent(true)
    }
  })
  return (
    <div className="w-full max-w-sm rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <header className="mb-6 text-center">
        <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
          Verifica tu correo
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
          Ingresa el código de 6 dígitos que te enviamos por correo
        </p>
      </header>

      <form className="space-y-4" onSubmit={handleSubmit(submit, userData)}>
        {codeResent && <Alert message="Código reenviado" type="success" duration={3000} onClose={() => setCodeResent(false)} />}
        {sucessfullCode && <Alert message="Código verificado" type="success" duration={3000} onClose={() => setSucessfullCode(false)} />}
        <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Correo electrónico
          <input
            type="email"
            name="email"
            value={userData.email}
            onChange={(e) => setUserData({...userData, email:e.target.value})}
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
            value={userData.code}
            onChange={(e) => setUserData({...userData, code: e.target.value.replace(/\D/g, "")})}
            placeholder="123456"
            className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-center text-sm tracking-[0.5em] text-zinc-900 placeholder:tracking-normal placeholder:text-zinc-400 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
          />
        </label>

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
        >
          {loading ? <Loading label="Verificando..." /> : "Verificar cuenta"}
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
        ¿No recibiste el código?{" "}
        <button
          type="button"
          disabled={resending}
          onClick={() => resendCode({ email: userData.email })}
          className="font-medium text-zinc-900 cursor-pointer underline-offset-4 hover:underline dark:text-zinc-100"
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
