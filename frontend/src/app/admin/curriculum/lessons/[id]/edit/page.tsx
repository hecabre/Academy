import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { LessonFormFields } from "@/components/admin/lesson-form-fields";
import { DangerZone } from "@/components/admin/danger-zone";

export default function EditLessonPage() {
  return (
    <>
      <PageHeader
        title="Editar lección"
        description="El video no se puede reemplazar aquí — sube uno nuevo si necesitas cambiarlo."
        backHref="/admin/curriculum"
        backLabel="Temario"
      />

      <AdminFormCard backHref="/admin/curriculum" submitLabel="Guardar cambios">
        <LessonFormFields
          showVideo={false}
          defaults={{ module: "diagnostico-y-planificacion", title: "Evaluación radiográfica inicial", order: "1" }}
        />
      </AdminFormCard>

      <div className="mt-6">
        <DangerZone
          title="Eliminar lección"
          description="Los alumnos ya no podrán ver esta lección ni su video."
          actionLabel="Eliminar lección"
        />
      </div>
    </>
  );
}
