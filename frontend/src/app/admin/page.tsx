import { PageHeader } from "@/components/admin/page-header";
import { StatusPill } from "@/components/admin/status-pill";

const SUMMARY = [
  { label: "Cursos publicados", value: "18" },
  { label: "Inscripciones este mes", value: "126" },
  { label: "Categorías activas", value: "7" },
  { label: "Pendientes de sincronizar con Stripe", value: "2" },
];

const RECENT_ENROLLMENTS = [
  { student: "Karla Mendoza", course: "Endodoncia clínica avanzada", date: "17 ago 2026", status: { label: "Pagado", tone: "success" as const } },
  { student: "Luis Fernández", course: "Ortodoncia interceptiva", date: "16 ago 2026", status: { label: "Pagado", tone: "success" as const } },
  { student: "Ana Torres", course: "Curso presencial: Rehabilitación oral", date: "16 ago 2026", status: { label: "Pendiente", tone: "warning" as const } },
  { student: "Diego Ramírez", course: "Odontopediatría integral", date: "15 ago 2026", status: { label: "Pagado", tone: "success" as const } },
];

export default function AdminOverviewPage() {
  return (
    <>
      <PageHeader
        title="Resumen"
        description="Vista general de la actividad de la academia."
      />

      <dl className="grid grid-cols-2 divide-y divide-zinc-200 overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm sm:grid-cols-4 sm:divide-x sm:divide-y-0 dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900">
        {SUMMARY.map((item) => (
          <div key={item.label} className="px-5 py-4">
            <dt className="text-xs font-medium text-zinc-500 dark:text-zinc-400">{item.label}</dt>
            <dd className="mt-1 text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
              {item.value}
            </dd>
          </div>
        ))}
      </dl>

      <div className="mt-8">
        <h3 className="mb-3 text-sm font-semibold text-zinc-900 dark:text-zinc-50">
          Últimas inscripciones
        </h3>
        <div className="overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
          <ul className="divide-y divide-zinc-100 dark:divide-zinc-800">
            {RECENT_ENROLLMENTS.map((row) => (
              <li key={`${row.student}-${row.course}`} className="flex items-center justify-between gap-4 px-5 py-3.5">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-zinc-900 dark:text-zinc-50">
                    {row.student}
                  </p>
                  <p className="truncate text-sm text-zinc-500 dark:text-zinc-400">{row.course}</p>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <span className="text-xs text-zinc-400 dark:text-zinc-500">{row.date}</span>
                  <StatusPill label={row.status.label} tone={row.status.tone} />
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </>
  );
}
