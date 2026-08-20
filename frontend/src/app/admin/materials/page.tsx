import Link from "next/link";
import { PageHeader } from "@/components/admin/page-header";
import { AdminTable, AdminTableCell } from "@/components/admin/admin-table";
import { AdminLinkButton } from "@/components/admin/admin-link-button";

const MATERIALS = [
  { id: 1, name: "Guía de instrumentación rotatoria.pdf", type: "PDF", course: "Endodoncia clínica avanzada", size: "2.4 MB", date: "12 ago 2026" },
  { id: 2, name: "Plantilla de historia clínica.docx", type: "DOCX", course: "Odontopediatría integral", size: "340 KB", date: "10 ago 2026" },
  { id: 3, name: "Radiografías de caso 3.zip", type: "ZIP", course: "Endodoncia clínica avanzada", size: "18.1 MB", date: "8 ago 2026" },
  { id: 4, name: "Video: técnica de arco recto.mp4", type: "MP4", course: "Ortodoncia interceptiva", size: "154 MB", date: "5 ago 2026" },
];

export default function AdminMaterialsPage() {
  return (
    <>
      <PageHeader
        title="Materiales"
        description="Archivos de apoyo disponibles para los cursos."
        action={<AdminLinkButton href="/admin/materials/new">+ Subir material</AdminLinkButton>}
      />

      <AdminTable headers={["Archivo", "Tipo", "Curso", "Tamaño", "Subido", ""]}>
        {MATERIALS.map((material) => (
          <tr key={material.name}>
            <AdminTableCell className="font-medium text-zinc-900 dark:text-zinc-50">
              {material.name}
            </AdminTableCell>
            <AdminTableCell className="font-mono text-xs text-zinc-500 dark:text-zinc-400">
              {material.type}
            </AdminTableCell>
            <AdminTableCell>{material.course}</AdminTableCell>
            <AdminTableCell>{material.size}</AdminTableCell>
            <AdminTableCell>{material.date}</AdminTableCell>
            <AdminTableCell className="text-right">
              <Link
                href={`/admin/materials/${material.id}/edit`}
                className="text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
              >
                Editar
              </Link>
            </AdminTableCell>
          </tr>
        ))}
      </AdminTable>
    </>
  );
}
