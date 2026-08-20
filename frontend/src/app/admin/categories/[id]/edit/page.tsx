import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { CategoryFormFields } from "@/components/admin/category-form-fields";
import { DangerZone } from "@/components/admin/danger-zone";

export default function EditCategoryPage() {
  return (
    <>
      <PageHeader
        title="Editar categoría"
        backHref="/admin/categories"
        backLabel="Categorías"
      />

      <AdminFormCard backHref="/admin/categories" submitLabel="Guardar cambios">
        <CategoryFormFields defaults={{ name: "Endodoncia", slug: "endodoncia" }} />
      </AdminFormCard>

      <div className="mt-6">
        <DangerZone
          title="Eliminar categoría"
          description="Los cursos que la usan no se eliminan, solo quedan sin esta categoría."
          actionLabel="Eliminar categoría"
        />
      </div>
    </>
  );
}
