import { PageHeader } from "@/components/admin/page-header";
import { StatusPill } from "@/components/admin/status-pill";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const SEMINARS = [
  {
    title: "Rehabilitación oral — jornada intensiva",
    location: "Hotel Fiesta Americana, CDMX",
    modality: "Presencial",
    when: "22 ago 2026 · 9:00 AM",
    capacity: "40 / 60 cupos",
    price: "$3,800 MXN",
    status: { label: "Próximo", tone: "info" as const },
    stripe: { label: "Pendiente", tone: "warning" as const },
  },
  {
    title: "Actualización en endodoncia rotatoria",
    location: null,
    modality: "En vivo",
    when: "28 ago 2026 · 6:00 PM (CDMX)",
    capacity: "112 / 150 cupos",
    price: "$1,200 MXN",
    status: { label: "Próximo", tone: "info" as const },
    stripe: { label: "Sincronizado", tone: "success" as const },
  },
  {
    title: "Manejo de urgencias en odontopediatría",
    location: null,
    modality: "En vivo",
    when: "5 ago 2026 · 5:00 PM (CDMX)",
    capacity: "98 / 100 cupos",
    price: "$950 MXN",
    status: { label: "Realizado", tone: "neutral" as const },
    stripe: { label: "Sincronizado", tone: "success" as const },
  },
  {
    title: "Ortodoncia interceptiva — taller práctico",
    location: "Centro de Convenciones, Guadalajara",
    modality: "Presencial",
    when: "30 jul 2026 · 10:00 AM",
    capacity: "25 / 30 cupos",
    price: "$4,200 MXN",
    status: { label: "Cancelado", tone: "warning" as const },
    stripe: { label: "Sin sincronizar", tone: "neutral" as const },
  },
];

export default function AdminSeminarsPage() {
  return (
    <>
      <PageHeader
        title="Seminarios"
        description="Eventos presenciales y en vivo de un solo día."
        action={<AdminLinkButton href="/admin/seminars/new">+ Nuevo seminario</AdminLinkButton>}
      />

      <AdminTable headers={["Seminario", "Modalidad", "Fecha y hora", "Cupo", "Precio", "Estado", "Stripe", ""]}>
        {SEMINARS.map((seminar) => (
          <tr key={seminar.title}>
            <AdminTableCell>
              <p className="font-medium text-zinc-900 dark:text-zinc-50">{seminar.title}</p>
              {seminar.location && (
                <p className="text-xs text-zinc-500 dark:text-zinc-400">{seminar.location}</p>
              )}
            </AdminTableCell>
            <AdminTableCell>{seminar.modality}</AdminTableCell>
            <AdminTableCell>{seminar.when}</AdminTableCell>
            <AdminTableCell>{seminar.capacity}</AdminTableCell>
            <AdminTableCell>{seminar.price}</AdminTableCell>
            <AdminTableCell>
              <StatusPill label={seminar.status.label} tone={seminar.status.tone} />
            </AdminTableCell>
            <AdminTableCell>
              <StatusPill label={seminar.stripe.label} tone={seminar.stripe.tone} />
            </AdminTableCell>
            <AdminTableCell className="text-right">
              <button
                type="button"
                className="text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
              >
                Editar
              </button>
            </AdminTableCell>
          </tr>
        ))}
      </AdminTable>
    </>
  );
}
