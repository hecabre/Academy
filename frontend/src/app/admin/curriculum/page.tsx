import Link from "next/link";
import { PageHeader } from "@/components/admin/page-header";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const CURRICULUM = [
  {
    course: "Endodoncia clínica avanzada",
    modules: [
      { id: 1, name: "Módulo 1 — Diagnóstico y planificación", lessons: 5 },
      { id: 2, name: "Módulo 2 — Instrumentación rotatoria", lessons: 7 },
      { id: 3, name: "Módulo 3 — Casos clínicos complejos", lessons: 4 },
    ],
  },
  {
    course: "Ortodoncia interceptiva",
    modules: [
      { id: 4, name: "Módulo 1 — Crecimiento craneofacial", lessons: 6 },
      { id: 5, name: "Módulo 2 — Aparatología removible", lessons: 8 },
    ],
  },
  {
    course: "Odontopediatría integral",
    modules: [
      { id: 6, name: "Módulo 1 — Manejo de conducta", lessons: 3 },
      { id: 7, name: "Módulo 2 — Odontología preventiva", lessons: 5 },
      { id: 8, name: "Módulo 3 — Traumatología dental infantil", lessons: 4 },
    ],
  },
];

export default function AdminCurriculumPage() {
  return (
    <>
      <PageHeader
        title="Temario"
        description="Módulos y lecciones organizados por curso."
        action={
          <div className="flex gap-3">
            <AdminLinkButton href="/admin/curriculum/lessons/new">+ Nueva lección</AdminLinkButton>
            <AdminLinkButton href="/admin/curriculum/new">+ Nuevo módulo</AdminLinkButton>
          </div>
        }
      />

      <div className="space-y-3">
        {CURRICULUM.map((entry) => (
          <details
            key={entry.course}
            className="group overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm open:pb-2 dark:border-zinc-800 dark:bg-zinc-900"
            open
          >
            <summary className="flex cursor-pointer list-none items-center justify-between px-5 py-4 text-sm font-semibold text-zinc-900 select-none dark:text-zinc-50">
              <span>{entry.course}</span>
              <span className="flex items-center gap-3">
                <span className="text-xs font-normal text-zinc-500 dark:text-zinc-400">
                  {entry.modules.length} módulos
                </span>
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="h-4 w-4 text-zinc-400 transition-transform group-open:rotate-180"
                  aria-hidden="true"
                >
                  <path d="m6 9 6 6 6-6" />
                </svg>
              </span>
            </summary>

            <ul className="divide-y divide-zinc-100 border-t border-zinc-100 dark:divide-zinc-800 dark:border-zinc-800">
              {entry.modules.map((module) => (
                <li key={module.id} className="flex items-center justify-between px-5 py-3 text-sm">
                  <span className="text-zinc-700 dark:text-zinc-300">{module.name}</span>
                  <span className="flex shrink-0 items-center gap-4">
                    <span className="text-xs text-zinc-500 dark:text-zinc-400">
                      {module.lessons} lecciones
                    </span>
                    <Link
                      href={`/admin/curriculum/${module.id}/edit`}
                      className="text-xs font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
                    >
                      Editar
                    </Link>
                  </span>
                </li>
              ))}
            </ul>
          </details>
        ))}
      </div>
    </>
  );
}
