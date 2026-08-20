import { PageHeader } from "@/components/admin/page-header";
import { AdminFormCard } from "@/components/admin/admin-form-card";
import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";

export default function NewSeminarPage() {
  return (
    <>
      <PageHeader
        title="Nuevo seminario"
        description="Evento presencial o en vivo de un solo día, con cupo limitado."
        backHref="/admin/seminars"
        backLabel="Seminarios"
      />

      <AdminFormCard backHref="/admin/seminars" submitLabel="Crear seminario">
        <AdminField label="Título" htmlFor="title" required>
          <AdminInput id="title" name="title" placeholder="Rehabilitación oral — jornada intensiva" required />
        </AdminField>

        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Modalidad" htmlFor="modality" required>
            <AdminSelect id="modality" name="modality" defaultValue="presential">
              <option value="presential">Presencial</option>
              <option value="live">En vivo</option>
            </AdminSelect>
          </AdminField>
          <AdminField label="Cupo" htmlFor="capacity" required>
            <AdminInput id="capacity" name="capacity" type="number" min={1} placeholder="60" required />
          </AdminField>
        </div>

        <div className="grid gap-5 sm:grid-cols-3">
          <AdminField label="Fecha" htmlFor="date" required>
            <AdminInput id="date" name="date" type="date" required />
          </AdminField>
          <AdminField label="Hora" htmlFor="time" required>
            <AdminInput id="time" name="time" type="time" required />
          </AdminField>
          <AdminField label="Precio" htmlFor="price" required>
            <AdminInput id="price" name="price" type="number" min={0} step="0.01" placeholder="0.00" required />
          </AdminField>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <AdminField label="Ubicación" htmlFor="location" hint="Aparece en el correo de confirmación de entrada.">
            <AdminInput id="location" name="location" placeholder="Hotel Fiesta Americana, CDMX" />
          </AdminField>
          <AdminField label="Link de Google Maps" htmlFor="location_link" hint="A dónde lleva al tocar la ubicación en el correo.">
            <AdminInput id="location_link" name="location_link" type="url" placeholder="https://maps.app.goo.gl/..." />
          </AdminField>
        </div>
      </AdminFormCard>
    </>
  );
}
