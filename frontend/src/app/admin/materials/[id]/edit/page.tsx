import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { MaterialFormFields } from "@/components/admin/material-form-fields";
import { DangerZone } from "@/components/admin/danger-zone";

export default function EditMaterialPage() {
  return (
    <>
      <PageHeader
        title="Editar material"
        description="El archivo no se puede reemplazar aquí — sube uno nuevo si necesitas cambiarlo."
        backHref="/admin/materials"
        backLabel="Materiales"
      />

      <AdminFormCard backHref="/admin/materials" submitLabel="Guardar cambios">
        <MaterialFormFields
          showFile={false}
          defaults={{ name: "Guía de instrumentación rotatoria.pdf", course: "endodoncia-clinica-avanzada" }}
        />
      </AdminFormCard>

      <div className="mt-6">
        <DangerZone
          title="Eliminar material"
          description="Los alumnos ya no podrán ver ni descargar este archivo."
          actionLabel="Eliminar material"
        />
      </div>
    </>
  );
}
