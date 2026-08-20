import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";

export default function NewModulePage() {
  return (
    <>
      <PageHeader
        title="Nuevo módulo"
        description="Las lecciones se agregan por separado una vez creado el módulo."
        backHref="/admin/curriculum"
        backLabel="Temario"
      />

      <AdminFormCard backHref="/admin/curriculum" submitLabel="Crear módulo">
        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Curso" htmlFor="course" required>
            <AdminSelect id="course" name="course" defaultValue="">
              <option value="" disabled>Selecciona un curso</option>
              <option value="endodoncia-clinica-avanzada">Endodoncia clínica avanzada</option>
              <option value="ortodoncia-interceptiva">Ortodoncia interceptiva</option>
              <option value="odontopediatria-integral">Odontopediatría integral</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Nombre del módulo" htmlFor="title" required>
            <AdminInput id="title" name="title" placeholder="Diagnóstico y planificación" required />
          </AdminField>
        </div>

        <AdminField label="Orden" htmlFor="order" hint="Posición del módulo dentro del temario del curso.">
          <AdminInput id="order" name="order" type="number" min={1} placeholder="1" />
        </AdminField>
      </AdminFormCard>
    </>
  );
}
