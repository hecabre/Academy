import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminTextarea } from "@/components/admin/admin-textarea";
import type { CategoryFormDefaults } from "../../../interfaces/admin.interface";

export function CategoryFormFields({ defaults = {} }: { defaults?: CategoryFormDefaults }) {
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2">
        <AdminField label="Nombre" htmlFor="name" required>
          <AdminInput id="name" name="name" defaultValue={defaults.name} placeholder="Ortodoncia" required />
        </AdminField>
        <AdminField label="Slug" htmlFor="slug" hint="Se usa en la URL del catálogo." required>
          <AdminInput id="slug" name="slug" defaultValue={defaults.slug} placeholder="ortodoncia" required />
        </AdminField>
      </div>

      <AdminField label="Descripción" htmlFor="description" hint="Opcional — se muestra en la página de la categoría.">
        <AdminTextarea id="description" name="description" defaultValue={defaults.description} rows={3} placeholder="Breve descripción de la categoría" />
      </AdminField>
    </>
  );
}
