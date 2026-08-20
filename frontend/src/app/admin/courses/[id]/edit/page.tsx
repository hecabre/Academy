import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { CourseFormFields } from "@/components/admin/course-form-fields";
import { DangerZone } from "@/components/admin/danger-zone";

export default function EditCoursePage() {
  return (
    <>
      <PageHeader
        title="Editar curso"
        description="Los cambios de precio generan un nuevo precio en Stripe; el anterior se archiva."
        backHref="/admin/courses"
        backLabel="Cursos"
      />

      <AdminFormCard backHref="/admin/courses" submitLabel="Guardar cambios">
        <CourseFormFields
          defaults={{
            title: "Endodoncia clínica avanzada",
            slug: "endodoncia-clinica-avanzada",
            short_description: "Domina las técnicas rotatorias más recientes.",
            description: "Curso completo de endodoncia clínica con casos reales y seguimiento personalizado.",
            category: "endodoncia",
            level: "advanced",
            status: "published",
            price: "4500",
          }}
        />
      </AdminFormCard>

      <div className="mt-6">
        <DangerZone
          title="Eliminar curso"
          description="El curso se archiva (no se borra) y se desactiva también en Stripe. Los alumnos ya inscritos conservan su acceso."
          actionLabel="Eliminar curso"
        />
      </div>
    </>
  );
}
