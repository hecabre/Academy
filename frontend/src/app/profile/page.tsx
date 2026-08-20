export default function ProfilePage() {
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

        {/* Datos del usuario (GET /api/auth/me/) */}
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
                Nombre Apellido
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Correo electrónico
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                usuario@ejemplo.com
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Teléfono
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                55 0000 0000
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Fecha de registro
              </dt>
              <dd className="mt-1 text-sm text-zinc-900 dark:text-zinc-50">
                13 de agosto de 2026
              </dd>
            </div>

            <div>
              <dt className="text-sm font-medium text-zinc-500 dark:text-zinc-400">
                Estado de la cuenta
              </dt>
              <dd className="mt-1">
                <span className="inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300">
                  Verificada
                </span>
              </dd>
            </div>
          </dl>
        </section>

        {/* Zona horaria (PATCH /api/auth/me/) */}
        <section className="rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
          <h2 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            Zona horaria
          </h2>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            Se usa para que los recordatorios de sesiones en vivo lleguen en
            tu hora local
          </p>

          <form className="mt-6 space-y-4">
            <label
              htmlFor="timezone"
              className="block text-sm font-medium text-zinc-700 dark:text-zinc-300"
            >
              Zona horaria
              <select
                id="timezone"
                name="timezone"
                className="mt-1 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-50"
              >
                <option value="America/Mexico_City">America/Mexico_City</option>
                <option value="America/Bogota">America/Bogota</option>
                <option value="America/Panama">America/Panama</option>
              </select>
            </label>

            <button
              type="submit"
              className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
            >
              Guardar
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
