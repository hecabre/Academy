import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { MaterialFormFields } from "@/components/admin/material-form-fields";

export default function NewMaterialPage() {
  return (
    <>
      <PageHeader
        title="Subir material"
        description="Archivos de apoyo disponibles para los alumnos de un curso."
        backHref="/admin/materials"
        backLabel="Materiales"
      />

      <AdminFormCard backHref="/admin/materials" submitLabel="Subir material">
        <MaterialFormFields />
      </AdminFormCard>
    </>
  );
}
