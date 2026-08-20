import Link from "next/link";
import { PageHeader } from "@/components/admin/page-header";
import { StatusPill } from "@/components/admin/status-pill";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const COURSES = [
  {
    id: 1,
    title: "Endodoncia clínica avanzada",
    category: "Endodoncia",
    price: "$4,500 MXN",
    modality: "En línea",
    status: { label: "Publicado", tone: "success" as const },
    stripe: { label: "Sincronizado", tone: "success" as const },
  },
  {
    id: 2,
    title: "Ortodoncia interceptiva",
    category: "Ortodoncia",
    price: "$5,200 MXN",
    modality: "En línea + En vivo",
    status: { label: "Publicado", tone: "success" as const },
    stripe: { label: "Sincronizado", tone: "success" as const },
  },
  {
    id: 3,
    title: "Rehabilitación oral",
    category: "Rehabilitación",
    price: "$3,800 MXN",
    modality: "Presencial",
    status: { label: "Publicado", tone: "success" as const },
    stripe: { label: "Pendiente", tone: "warning" as const },
  },
  {
    id: 4,
    title: "Odontopediatría integral",
    category: "Odontopediatría",
    price: "$2,900 MXN",
    modality: "En línea",
    status: { label: "Borrador", tone: "neutral" as const },
    stripe: { label: "Sin sincronizar", tone: "neutral" as const },
  },
];

export default function AdminCoursesPage() {
  return (
    <>
      <PageHeader
        title="Cursos"
        description="Catálogo de cursos y su estado de sincronización con Stripe."
        action={<AdminLinkButton href="/admin/courses/new">+ Nuevo curso</AdminLinkButton>}
      />

      <AdminTable headers={["Curso", "Categoría", "Precio", "Modalidad", "Estado", "Stripe", ""]}>
        {COURSES.map((course) => (
          <tr key={course.title}>
            <AdminTableCell className="font-medium text-zinc-900 dark:text-zinc-50">
              {course.title}
            </AdminTableCell>
            <AdminTableCell>{course.category}</AdminTableCell>
            <AdminTableCell>{course.price}</AdminTableCell>
            <AdminTableCell>{course.modality}</AdminTableCell>
            <AdminTableCell>
              <StatusPill label={course.status.label} tone={course.status.tone} />
            </AdminTableCell>
            <AdminTableCell>
              <StatusPill label={course.stripe.label} tone={course.stripe.tone} />
            </AdminTableCell>
            <AdminTableCell className="text-right">
              <Link
                href={`/admin/courses/${course.id}/edit`}
                className="text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
              >
                Editar
              </Link>
            </AdminTableCell>
          </tr>
        ))}
      </AdminTable>
    </>
  );
}
