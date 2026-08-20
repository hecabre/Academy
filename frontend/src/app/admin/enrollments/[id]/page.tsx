import { PageHeader } from "@/components/admin/page-header";
import { StatusPill } from "@/components/admin/status-pill";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminSelect } from "@/components/admin/admin-select";
import { AdminInput } from "@/components/admin/admin-input";

const DETAIL_ROWS = [
  { label: "Alumno", value: "Karla Mendoza" },
  { label: "Correo", value: "karla.mendoza@example.com" },
  { label: "Curso", value: "Endodoncia clínica avanzada" },
  { label: "Modalidad", value: "En línea" },
  { label: "Inscrito el", value: "17 ago 2026, 10:42 AM" },
];

export default function EnrollmentDetailPage() {
  return (
    <>
      <PageHeader
        title="Inscripción de Karla Mendoza"
        backHref="/admin/enrollments"
        backLabel="Inscripciones"
        action={<StatusPill label="Pagado" tone="success" />}
      />

      <div className="mb-6 overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <dl className="divide-y divide-zinc-100 dark:divide-zinc-800">
          {DETAIL_ROWS.map((row) => (
            <div key={row.label} className="grid grid-cols-3 gap-4 px-5 py-3 text-sm">
              <dt className="text-zinc-500 dark:text-zinc-400">{row.label}</dt>
              <dd className="col-span-2 text-zinc-900 dark:text-zinc-50">{row.value}</dd>
            </div>
          ))}
        </dl>
      </div>

      <p className="mb-3 text-sm font-medium text-zinc-700 dark:text-zinc-300">
        Estado del acceso
      </p>
      <AdminFormCard backHref="/admin/enrollments" submitLabel="Guardar cambios">
        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Estado" htmlFor="status" hint="Cambiarlo a «Cancelado» revoca el acceso al curso.">
            <AdminSelect id="status" name="status" defaultValue="paid">
              <option value="paid">Pagado</option>
              <option value="pending">Pendiente</option>
              <option value="cancelled">Cancelado</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Acceso expira" htmlFor="expires_at" hint="Déjalo vacío si el acceso no vence.">
            <AdminInput id="expires_at" name="expires_at" type="date" />
          </AdminField>
        </div>
      </AdminFormCard>
    </>
  );
}
