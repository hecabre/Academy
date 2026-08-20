import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { LessonFormFields } from "@/components/admin/lesson-form-fields";

export default function NewLessonPage() {
  return (
    <>
      <PageHeader
        title="Nueva lección"
        description="Agrega una lección con su video a un módulo existente."
        backHref="/admin/curriculum"
        backLabel="Temario"
      />

      <AdminFormCard backHref="/admin/curriculum" submitLabel="Crear lección">
        <LessonFormFields />
      </AdminFormCard>
    </>
  );
}
