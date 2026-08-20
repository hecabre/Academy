import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";
import { AdminCheckboxField } from "@/components/admin/admin-checkbox-field";

export default function NewEnrollmentPage() {
  return (
    <>
      <PageHeader
        title="Inscribir alumno"
        description="Para pagos recibidos fuera de la plataforma (ej. transferencia bancaria)."
        backHref="/admin/enrollments"
        backLabel="Inscripciones"
      />

      <AdminFormCard backHref="/admin/enrollments" submitLabel="Inscribir">
        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Correo del alumno" htmlFor="email" required>
            <AdminInput id="email" name="email" type="email" placeholder="alumno@ejemplo.com" required />
          </AdminField>
          <AdminField label="Curso" htmlFor="course_slug" required>
            <AdminSelect id="course_slug" name="course_slug" defaultValue="">
              <option value="" disabled>Selecciona un curso</option>
              <option value="endodoncia-clinica-avanzada">Endodoncia clínica avanzada</option>
              <option value="ortodoncia-interceptiva">Ortodoncia interceptiva</option>
              <option value="odontopediatria-integral">Odontopediatría integral</option>
            </AdminSelect>
          </AdminField>
        </div>

        <AdminField label="Modalidad" htmlFor="modality">
          <AdminSelect id="modality" name="modality" defaultValue="standard">
            <option value="standard">En línea</option>
            <option value="presential">Presencial</option>
            <option value="live">En vivo</option>
          </AdminSelect>
        </AdminField>

        <AdminCheckboxField
          id="send_email"
          name="send_email"
          label="Enviar correo de acceso"
          description="Le llega el aviso de que ya puede entrar al curso."
          defaultChecked
        />
      </AdminFormCard>
    </>
  );
}
