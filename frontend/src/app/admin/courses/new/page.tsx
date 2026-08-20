import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { CourseFormFields } from "@/components/admin/course-form-fields";

export default function NewCoursePage() {
  return (
    <>
      <PageHeader
        title="Nuevo curso"
        description="Se sube automáticamente a Stripe en cuanto tenga precio o alguna modalidad activa."
        backHref="/admin/courses"
        backLabel="Cursos"
      />

      <AdminFormCard backHref="/admin/courses" submitLabel="Crear curso">
        <CourseFormFields />
      </AdminFormCard>
    </>
  );
}
