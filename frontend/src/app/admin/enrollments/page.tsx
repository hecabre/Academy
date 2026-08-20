import Link from "next/link";
import { PageHeader } from "@/components/admin/page-header";
import { StatusPill } from "@/components/admin/status-pill";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const ENROLLMENTS = [
  { id: 1, student: "Karla Mendoza", email: "karla.mendoza@example.com", course: "Endodoncia clínica avanzada", date: "17 ago 2026", status: { label: "Pagado", tone: "success" as const } },
  { id: 2, student: "Luis Fernández", email: "luis.fernandez@example.com", course: "Ortodoncia interceptiva", date: "16 ago 2026", status: { label: "Pagado", tone: "success" as const } },
  { id: 3, student: "Ana Torres", email: "ana.torres@example.com", course: "Rehabilitación oral", date: "16 ago 2026", status: { label: "Pendiente", tone: "warning" as const } },
  { id: 4, student: "Diego Ramírez", email: "diego.ramirez@example.com", course: "Odontopediatría integral", date: "15 ago 2026", status: { label: "Pagado", tone: "success" as const } },
  { id: 5, student: "Sofía Vargas", email: "sofia.vargas@example.com", course: "Ortodoncia interceptiva", date: "14 ago 2026", status: { label: "Cancelado", tone: "neutral" as const } },
];

export default function AdminEnrollmentsPage() {
  return (
    <>
      <PageHeader
        title="Inscripciones"
        description="Alumnos inscritos y el estado de su pago."
        action={<AdminLinkButton href="/admin/enrollments/new">+ Inscribir alumno</AdminLinkButton>}
      />

      <AdminTable headers={["Alumno", "Curso", "Fecha", "Estado", ""]}>
        {ENROLLMENTS.map((enrollment) => (
          <tr key={enrollment.id}>
            <AdminTableCell>
              <p className="font-medium text-zinc-900 dark:text-zinc-50">{enrollment.student}</p>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">{enrollment.email}</p>
            </AdminTableCell>
            <AdminTableCell>{enrollment.course}</AdminTableCell>
            <AdminTableCell>{enrollment.date}</AdminTableCell>
            <AdminTableCell>
              <StatusPill label={enrollment.status.label} tone={enrollment.status.tone} />
            </AdminTableCell>
            <AdminTableCell className="text-right">
              <Link
                href={`/admin/enrollments/${enrollment.id}`}
                className="text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
              >
                Ver
              </Link>
            </AdminTableCell>
          </tr>
        ))}
      </AdminTable>
    </>
  );
}
