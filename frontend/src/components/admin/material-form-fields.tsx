import { AdminField } from "@/components/admin/admin-field";
import { AdminInput } from "@/components/admin/admin-input";
import { AdminSelect } from "@/components/admin/admin-select";
import { UploadDropzone } from "@/components/admin/upload-dropzone";
import type { MaterialFormDefaults } from "../../../interfaces/admin.interface";

export function MaterialFormFields({
  defaults = {},
  showFile = true,
}: {
  defaults?: MaterialFormDefaults;
  showFile?: boolean;
}) {
  return (
    <>
      {showFile && (
        <AdminField label="Archivo" htmlFor="file" hint="PDF, Word, ZIP, video o imagen." required>
          <UploadDropzone id="file" name="file" label="Arrastra un archivo o haz clic para elegirlo" hint="Hasta 200 MB" />
        </AdminField>
      )}

      <div className="grid gap-5 sm:grid-cols-2">
        <AdminField label="Nombre" htmlFor="name" hint="Como se mostrará a los alumnos." required>
          <AdminInput id="name" name="name" defaultValue={defaults.name} placeholder="Guía de instrumentación rotatoria" required />
        </AdminField>
        <AdminField label="Curso" htmlFor="course" required>
          <AdminSelect id="course" name="course" defaultValue={defaults.course ?? ""}>
            <option value="" disabled>Selecciona un curso</option>
            <option value="endodoncia-clinica-avanzada">Endodoncia clínica avanzada</option>
            <option value="ortodoncia-interceptiva">Ortodoncia interceptiva</option>
            <option value="odontopediatria-integral">Odontopediatría integral</option>
          </AdminSelect>
        </AdminField>
      </div>
    </>
  );
}
