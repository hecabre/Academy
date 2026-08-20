import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";
import { DangerZone } from "@/components/admin/danger-zone";

export default function EditModulePage() {
  return (
    <>
      <PageHeader title="Editar módulo" backHref="/admin/curriculum" backLabel="Temario" />

      <AdminFormCard backHref="/admin/curriculum" submitLabel="Guardar cambios">
        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Curso" htmlFor="course" required>
            <AdminSelect id="course" name="course" defaultValue="endodoncia-clinica-avanzada">
              <option value="endodoncia-clinica-avanzada">Endodoncia clínica avanzada</option>
              <option value="ortodoncia-interceptiva">Ortodoncia interceptiva</option>
              <option value="odontopediatria-integral">Odontopediatría integral</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Nombre del módulo" htmlFor="title" required>
            <AdminInput id="title" name="title" defaultValue="Diagnóstico y planificación" required />
          </AdminField>
        </div>

        <AdminField label="Orden" htmlFor="order">
          <AdminInput id="order" name="order" type="number" min={1} defaultValue="1" />
        </AdminField>
      </AdminFormCard>

      <div className="mt-6">
        <DangerZone
          title="Eliminar módulo"
          description="Sus lecciones también se eliminan del temario del curso."
          actionLabel="Eliminar módulo"
        />
      </div>
    </>
  );
}
