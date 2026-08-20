import Link from "next/link";
import { PageHeader } from "@/components/admin/page-header";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const CATEGORIES = [
  { id: 1, name: "Endodoncia", slug: "endodoncia", courses: 4 },
  { id: 2, name: "Ortodoncia", slug: "ortodoncia", courses: 6 },
  { id: 3, name: "Rehabilitación oral", slug: "rehabilitacion-oral", courses: 3 },
  { id: 4, name: "Odontopediatría", slug: "odontopediatria", courses: 5 },
  { id: 5, name: "Cirugía maxilofacial", slug: "cirugia-maxilofacial", courses: 2 },
];

export default function AdminCategoriesPage() {
  return (
    <>
      <PageHeader
        title="Categorías"
        description="Categorías usadas para clasificar el catálogo de cursos."
        action={<AdminLinkButton href="/admin/categories/new">+ Nueva categoría</AdminLinkButton>}
      />

      <AdminTable headers={["Nombre", "Slug", "Cursos", ""]}>
        {CATEGORIES.map((category) => (
          <tr key={category.slug}>
            <AdminTableCell className="font-medium text-zinc-900 dark:text-zinc-50">
              {category.name}
            </AdminTableCell>
            <AdminTableCell className="font-mono text-xs text-zinc-500 dark:text-zinc-400">
              {category.slug}
            </AdminTableCell>
            <AdminTableCell>{category.courses}</AdminTableCell>
            <AdminTableCell className="text-right">
              <Link
                href={`/admin/categories/${category.id}/edit`}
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
