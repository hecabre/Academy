import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";
import { UploadDropzone } from "@/components/admin/upload-dropzone";
import type { LessonFormDefaults } from "../../../interfaces/admin.interface";

export function LessonFormFields({
  defaults = {},
  showVideo = true,
}: {
  defaults?: LessonFormDefaults;
  showVideo?: boolean;
}) {
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2">
        <AdminField label="Módulo" htmlFor="module" required>
          <AdminSelect id="module" name="module" defaultValue={defaults.module ?? ""}>
            <option value="" disabled>Selecciona un módulo</option>
            <option value="diagnostico-y-planificacion">Endodoncia — Diagnóstico y planificación</option>
            <option value="instrumentacion-rotatoria">Endodoncia — Instrumentación rotatoria</option>
            <option value="crecimiento-craneofacial">Ortodoncia — Crecimiento craneofacial</option>
          </AdminSelect>
        </AdminField>
        <AdminField label="Título de la lección" htmlFor="title" required>
          <AdminInput id="title" name="title" defaultValue={defaults.title} placeholder="Evaluación radiográfica inicial" required />
        </AdminField>
      </div>

      <AdminField label="Orden" htmlFor="order" hint="Posición de la lección dentro del módulo.">
        <AdminInput id="order" name="order" type="number" min={1} defaultValue={defaults.order} placeholder="1" />
      </AdminField>

      {showVideo && (
        <AdminField label="Video" htmlFor="video" hint="Se sube en partes automáticamente; los alumnos lo ven una vez validado.">
          <UploadDropzone id="video" name="video" accept="video/*" label="Arrastra un video o haz clic para elegirlo" hint="MP4, hasta 2 GB" />
        </AdminField>
      )}
    </>
  );
}
