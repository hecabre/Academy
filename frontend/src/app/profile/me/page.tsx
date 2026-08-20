"use client";

import { useAuthStore } from "../../../../store/authStore";
import { useRouter } from "next/navigation";
import { useSubmitForm } from "../../../../hooks/useSubmitForm";
import { AuthUser } from "../../../../interfaces/authStore.interface";
import { Loading } from "@/components/ui/loading";
import { TIMEZONE_GROUPS } from "../../../../const/timezones";
import { useState, useRef, useEffect } from "react";
import { Alert } from "@/components/ui/alert";
import { handleSubmit } from "../../../../utils/handleSubmit";

export default function MeProfilePage() {
  const { isAuthenticated } = useAuthStore();
  const router = useRouter();
  const [timezone, setTimezone] = useState<string>("");
  const [success, setSuccess] = useState<boolean>(false);
  const [userData, setUserData] = useState<AuthUser | null>(null);
  const { submit, loading } = useSubmitForm<Record<string, never>, AuthUser>({
    route: "/api/auth/me/",
    method: "GET",
    onSuccess: (data) => {
      setUserData(data);
    },
    expectedStatus: 200,
  });
  const submitRef = useRef(submit);
  useEffect(() => {
    submitRef.current = submit;
  }, [submit]);

  useEffect(() => {
    if(!isAuthenticated) {
      router.push("/auth/login");
    }
    submitRef.current({});
  }, [isAuthenticated, router])

  const { submit: submitTimezone, loading: loadingTimezone} = useSubmitForm({
    route: "/api/auth/me/",
    method: "PATCH",
    expectedStatus: 200,
    onSuccess: () => {
      setSuccess(true);
      setTimeout(() => {
        setSuccess(false);
      }, 3000);
    },
    validate: () => {
      if (!timezone) return "Selecciona una zona horaria";
      return null;
    },
  })

  if (!isAuthenticated) return null

  const handleTimezoneChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setTimezone(e.target.value);
  };


  return (
    <main className="flex flex-1 justify-center bg-zinc-50 px-4 py-10 dark:bg-zinc-950">
      <div className="w-full max-w-2xl space-y-6">
        <header>
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Mi perfil
          </h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Consulta y administra la información de tu cuenta
          </p>
        </header>

        {loading && !userData && (
          <div className="flex justify-center py-16">
            <Loading label="Cargando perfil..." />
          </div>
        )}

        <section className="rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
          <h2 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Información personal
          </h2>

          <dl className="mt-6 grid gap-6 sm:grid-cols-2">
            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Nombre completo
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                {userData?.first_name} {userData?.last_name}
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Correo electrónico
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                {userData?.email}
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Teléfono
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                {userData?.phone}
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Fecha de registro
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                {userData?.date_joined
                  ? new Date(userData.date_joined).toLocaleDateString("es-MX")
                  : "—"}
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Estado de la cuenta
              </dt>
              <dd className="mt-1">
                <span className="inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300">
                  {userData?.is_verified ? "Verificada" : "No verificada"}
                </span>
              </dd>
            </div>
          </dl>
        </section>

        <section className="rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
          <h2 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Zona horaria
          </h2>

          <form
            className="mt-6 space-y-4"
            onSubmit={handleSubmit(submitTimezone, { timezone })}
          >
            <div>
              <label
                htmlFor="timezone"
                className="block text-sm font-medium text-zinc-700 dark:text-zinc-300"
              >
                Zona horaria
              </label>

              <div className="relative mt-1">
                <select
                  onChange={handleTimezoneChange}
                  id="timezone"
                  name="timezone"
                  defaultValue="America/Mexico_City"
                  aria-describedby="timezone-hint"
                  className="w-full appearance-none rounded-lg border border-zinc-300 bg-white py-2 pl-3 pr-10 text-sm text-zinc-900 shadow-sm transition-colors hover:border-zinc-400 focus:border-zinc-500 focus:outline-none focus:ring-2 focus:ring-zinc-500/20 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50 dark:hover:border-zinc-600 dark:focus:border-zinc-400"
                >
                  {TIMEZONE_GROUPS.map((group) => (
                    <optgroup key={group.label} label={group.label}>
                      {group.zones.map((timezone) => (
                        <option key={timezone.value} value={timezone.value}>
                          {timezone.label}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>

                <svg
                  className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400 dark:text-zinc-500"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                  aria-hidden="true"
                >
                  <path
                    fillRule="evenodd"
                    d="M5.23 7.21a.75.75 0 0 1 1.06.02L10 11.06l3.71-3.83a.75.75 0 1 1 1.08 1.04l-4.25 4.39a.75.75 0 0 1-1.08 0L5.21 8.27a.75.75 0 0 1 .02-1.06Z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>

              <p
                id="timezone-hint"
                className="mt-1.5 text-xs text-zinc-500 dark:text-zinc-400"
              >
                Se usará para los recordatorios de sesiones en vivo en tu hora
                local.
              </p>
            </div>

            <button
              type="submit"
              disabled={loadingTimezone}
              className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
            >
              {loadingTimezone ? <Loading label="Guardando..." /> : "Guardar"}
            </button>
          </form>

          {success && (
            <Alert
              type="success"
              message="Zona horaria actualizada correctamente"
              onClose={() => setSuccess(false)}
            />
          )}
        </section>
      </div>
    </main>
  );
}
