import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { CategoryFormFields } from "@/components/admin/category-form-fields";

export default function NewCategoryPage() {
  return (
    <>
      <PageHeader
        title="Nueva categoría"
        description="Se usa para clasificar el catálogo de cursos."
        backHref="/admin/categories"
        backLabel="Categorías"
      />

      <AdminFormCard backHref="/admin/categories" submitLabel="Crear categoría">
        <CategoryFormFields />
      </AdminFormCard>
    </>
  );
}
