import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";
import { AdminCheckboxField } from "@/components/admin/admin-checkbox-field";

export default function NewManualOrderPage() {
  return (
    <>
      <PageHeader
        title="Registrar orden manual"
        description="Para pagos recibidos fuera de Stripe (ej. transferencia o efectivo). Activa el acceso del alumno de inmediato."
        backHref="/admin/payments"
        backLabel="Pagos"
      />

      <AdminFormCard backHref="/admin/payments" submitLabel="Registrar orden">
        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Curso" htmlFor="course_slug" required>
            <AdminSelect id="course_slug" name="course_slug" defaultValue="">
              <option value="" disabled>Selecciona un curso</option>
              <option value="endodoncia-clinica-avanzada">Endodoncia clínica avanzada</option>
              <option value="ortodoncia-interceptiva">Ortodoncia interceptiva</option>
              <option value="odontopediatria-integral">Odontopediatría integral</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Modalidad" htmlFor="modality">
            <AdminSelect id="modality" name="modality" defaultValue="standard">
              <option value="standard">En línea</option>
              <option value="presential">Presencial</option>
              <option value="live">En vivo</option>
            </AdminSelect>
          </AdminField>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Correo del comprador" htmlFor="email" required>
            <AdminInput id="email" name="email" type="email" placeholder="alumno@ejemplo.com" required />
          </AdminField>
          <AdminField label="Nombre completo" htmlFor="name" required>
            <AdminInput id="name" name="name" placeholder="Nombre del comprador" required />
          </AdminField>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Teléfono" htmlFor="phone" hint="Opcional.">
            <AdminInput id="phone" name="phone" type="tel" placeholder="55 5555 5555" />
          </AdminField>
          <AdminField label="Monto" htmlFor="amount" hint="Déjalo vacío para usar el precio actual del curso.">
            <AdminInput id="amount" name="amount" type="number" min={0} step="0.01" placeholder="0.00" />
          </AdminField>
        </div>

        <AdminCheckboxField
          id="send_email"
          name="send_email"
          label="Enviar correo de confirmación"
          description="Le llega el aviso de que ya puede entrar al curso."
          defaultChecked
        />
      </AdminFormCard>
    </>
  );
}
