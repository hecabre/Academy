import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminTextarea } from "@/components/admin/admin-textarea";
import { AdminSelect } from "@/components/admin/admin-select";
import { AdminCheckboxField } from "@/components/admin/admin-checkbox-field";
import { UploadDropzone } from "@/components/admin/upload-dropzone";
import type { CourseFormDefaults } from "../../../interfaces/admin.interface";

/** Campos compartidos entre "Nuevo curso" y "Editar curso" — mismos
 * `name` que espera `CourseAdminSerializer` en el backend. */
export function CourseFormFields({ defaults = {} }: { defaults?: CourseFormDefaults }) {
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2">
        <AdminField label="Título" htmlFor="title" required>
          <AdminInput id="title" name="title" defaultValue={defaults.title} placeholder="Endodoncia clínica avanzada" required />
        </AdminField>
        <AdminField label="Slug" htmlFor="slug" hint="Se usa en la URL pública del curso." required>
          <AdminInput id="slug" name="slug" defaultValue={defaults.slug} placeholder="endodoncia-clinica-avanzada" required />
        </AdminField>
      </div>

      <AdminField label="Descripción corta" htmlFor="short_description" hint="Aparece en las tarjetas del catálogo.">
        <AdminInput id="short_description" name="short_description" defaultValue={defaults.short_description} placeholder="Resumen breve del curso" />
      </AdminField>

      <AdminField label="Descripción" htmlFor="description">
        <AdminTextarea id="description" name="description" defaultValue={defaults.description} rows={4} placeholder="Descripción completa del curso" />
      </AdminField>

      <AdminField label="Miniatura" htmlFor="thumbnail" hint="Se muestra en el catálogo y en las tarjetas del curso.">
        <UploadDropzone id="thumbnail" name="thumbnail" accept="image/*" label="Arrastra una imagen o haz clic para elegirla" hint="PNG o JPG, hasta 5 MB" />
      </AdminField>

      <div className="grid gap-5 sm:grid-cols-3">
        <AdminField label="Categoría" htmlFor="category">
          <AdminSelect id="category" name="category" defaultValue={defaults.category ?? ""}>
            <option value="" disabled>Selecciona una categoría</option>
            <option value="endodoncia">Endodoncia</option>
            <option value="ortodoncia">Ortodoncia</option>
            <option value="rehabilitacion-oral">Rehabilitación oral</option>
            <option value="odontopediatria">Odontopediatría</option>
          </AdminSelect>
        </AdminField>
        <AdminField label="Nivel" htmlFor="level">
          <AdminSelect id="level" name="level" defaultValue={defaults.level ?? "beginner"}>
            <option value="beginner">Principiante</option>
            <option value="advanced">Avanzado</option>
            <option value="expert">Experto</option>
          </AdminSelect>
        </AdminField>
        <AdminField label="Estado" htmlFor="status">
          <AdminSelect id="status" name="status" defaultValue={defaults.status ?? "draft"}>
            <option value="draft">Borrador</option>
            <option value="published">Publicado</option>
          </AdminSelect>
        </AdminField>
      </div>

      <AdminField label="Precio (en línea)" htmlFor="price" hint="En pesos mexicanos. Déjalo en 0 si el curso solo tendrá modalidad presencial o en vivo.">
        <AdminInput id="price" name="price" type="number" min={0} step="0.01" defaultValue={defaults.price} placeholder="0.00" />
      </AdminField>

      <div className="space-y-3">
        <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">Modalidades adicionales</p>

        <AdminCheckboxField
          id="is_presential"
          name="is_presential"
          label="Presencial"
          description="El curso también se imparte de forma presencial."
          defaultChecked={defaults.is_presential}
        />
        <div className="grid gap-5 pl-7 sm:grid-cols-2">
          <AdminField label="Precio presencial" htmlFor="presential_price">
            <AdminInput id="presential_price" name="presential_price" type="number" min={0} step="0.01" defaultValue={defaults.presential_price} placeholder="0.00" />
          </AdminField>
          <AdminField label="Cupo presencial" htmlFor="presential_capacity">
            <AdminInput id="presential_capacity" name="presential_capacity" type="number" min={0} defaultValue={defaults.presential_capacity} placeholder="0" />
          </AdminField>
        </div>
        <div className="grid gap-5 pl-7 sm:grid-cols-2">
          <AdminField label="Ubicación" htmlFor="location" hint="Aparece en el correo de confirmación de entrada.">
            <AdminInput id="location" name="location" defaultValue={defaults.location} placeholder="Hotel Fiesta Americana, CDMX" />
          </AdminField>
          <AdminField label="Link de Google Maps" htmlFor="location_link" hint="A dónde lleva al tocar la ubicación en el correo.">
            <AdminInput id="location_link" name="location_link" type="url" defaultValue={defaults.location_link} placeholder="https://maps.app.goo.gl/..." />
          </AdminField>
        </div>

        <AdminCheckboxField
          id="is_live"
          name="is_live"
          label="En vivo"
          description="El curso se transmite en vivo en una fecha programada."
          defaultChecked={defaults.is_live}
        />
        <div className="grid gap-5 pl-7 sm:grid-cols-2">
          <AdminField label="Precio en vivo" htmlFor="live_price">
            <AdminInput id="live_price" name="live_price" type="number" min={0} step="0.01" defaultValue={defaults.live_price} placeholder="0.00" />
          </AdminField>
          <AdminField label="Cupo en vivo" htmlFor="live_capacity">
            <AdminInput id="live_capacity" name="live_capacity" type="number" min={0} defaultValue={defaults.live_capacity} placeholder="0" />
          </AdminField>
        </div>

        <AdminCheckboxField
          id="is_one_day_event"
          name="is_one_day_event"
          label="Evento de un solo día"
          description="Se puede comprar sin crear cuenta (ej. un seminario)."
          defaultChecked={defaults.is_one_day_event}
        />
      </div>
    </>
  );
}
