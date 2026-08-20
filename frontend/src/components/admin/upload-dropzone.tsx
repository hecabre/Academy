import type { UploadDropzoneProps } from "../../../interfaces/admin.interface";

/** Zona de carga de archivos (imagen/video/documento) — visual únicamente.
 * En el flujo real esto dispara `/api/uploads/presign/` y luego
 * `/api/uploads/confirm/` o `/complete/` para video multipart; aquí solo
 * se representa la interfaz de selección. */
export function UploadDropzone({ id, name, accept, label, hint }: UploadDropzoneProps) {
  return (
    <div>
      <label
        htmlFor={id}
        className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed border-zinc-300 bg-zinc-50 px-6 py-8 text-center transition-colors hover:border-zinc-400 hover:bg-zinc-100 dark:border-zinc-700 dark:bg-zinc-950 dark:hover:border-zinc-600 dark:hover:bg-zinc-900"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="h-6 w-6 text-zinc-400" aria-hidden="true">
          <path d="M12 3v12" />
          <path d="m7 8 5-5 5 5" />
          <path d="M5 21h14a2 2 0 0 0 2-2v-5a2 2 0 0 0-2-2h-1" />
          <path d="M5 21a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h1" />
        </svg>
        <span className="text-sm font-medium text-zinc-700 dark:text-zinc-300">{label}</span>
        <span className="text-xs text-zinc-500 dark:text-zinc-400">{hint}</span>
        <input id={id} name={name} type="file" accept={accept} className="sr-only" />
      </label>
    </div>
  );
}
