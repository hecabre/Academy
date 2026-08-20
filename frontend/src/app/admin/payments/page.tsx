import { PageHeader } from "@/components/admin/page-header";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const BY_COURSE = [
  { title: "Endodoncia clínica avanzada", purchases: 42, revenue: "$189,000 MXN" },
  { title: "Ortodoncia interceptiva", purchases: 31, revenue: "$161,200 MXN" },
  { title: "Rehabilitación oral", purchases: 18, revenue: "$68,400 MXN" },
  { title: "Odontopediatría integral", purchases: 12, revenue: "$34,800 MXN" },
];

const BY_CATEGORY = [
  { name: "Endodoncia", purchases: 42, revenue: "$189,000 MXN" },
  { name: "Ortodoncia", purchases: 31, revenue: "$161,200 MXN" },
  { name: "Rehabilitación oral", purchases: 18, revenue: "$68,400 MXN" },
  { name: "Odontopediatría", purchases: 12, revenue: "$34,800 MXN" },
];

const TOTALS = { purchases: 103, revenue: "$453,400 MXN" };

export default function AdminPaymentsPage() {
  return (
    <>
      <PageHeader
        title="Pagos"
        description="Reporte de ventas confirmadas."
        action={<AdminLinkButton href="/admin/payments/new">+ Registrar orden manual</AdminLinkButton>}
      />

      <dl className="mb-8 grid grid-cols-2 divide-x divide-zinc-200 overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900">
        <div className="px-5 py-4">
          <dt className="text-xs font-medium text-zinc-500 dark:text-zinc-400">Ventas totales</dt>
          <dd className="mt-1 text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            {TOTALS.purchases}
          </dd>
        </div>
        <div className="px-5 py-4">
          <dt className="text-xs font-medium text-zinc-500 dark:text-zinc-400">Ingresos totales</dt>
          <dd className="mt-1 text-2xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            {TOTALS.revenue}
          </dd>
        </div>
      </dl>

      <h3 className="mb-3 text-sm font-semibold text-zinc-900 dark:text-zinc-50">Por curso</h3>
      <div className="mb-8">
        <AdminTable headers={["Curso", "Ventas", "Ingresos"]}>
          {BY_COURSE.map((row) => (
            <tr key={row.title}>
              <AdminTableCell className="font-medium text-zinc-900 dark:text-zinc-50">{row.title}</AdminTableCell>
              <AdminTableCell>{row.purchases}</AdminTableCell>
              <AdminTableCell>{row.revenue}</AdminTableCell>
            </tr>
          ))}
        </AdminTable>
      </div>

      <h3 className="mb-3 text-sm font-semibold text-zinc-900 dark:text-zinc-50">Por categoría</h3>
      <AdminTable headers={["Categoría", "Ventas", "Ingresos"]}>
        {BY_CATEGORY.map((row) => (
          <tr key={row.name}>
            <AdminTableCell className="font-medium text-zinc-900 dark:text-zinc-50">{row.name}</AdminTableCell>
            <AdminTableCell>{row.purchases}</AdminTableCell>
            <AdminTableCell>{row.revenue}</AdminTableCell>
          </tr>
        ))}
      </AdminTable>
    </>
  );
}
