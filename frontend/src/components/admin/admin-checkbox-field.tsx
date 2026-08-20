import type { AdminCheckboxFieldProps } from "../../../interfaces/admin.interface";

/** Fila de checkbox con etiqueta y descripción — usada para activar
 * modalidades (presencial/en vivo) u otras banderas booleanas. */
export function AdminCheckboxField({ label, description, id, className = "", ...props }: AdminCheckboxFieldProps) {
  return (
    <label
      htmlFor={id}
      className="flex items-start gap-3 rounded-lg border border-zinc-200 p-3 dark:border-zinc-800"
    >
      <input
        {...props}
        id={id}
        type="checkbox"
        className={`mt-0.5 h-4 w-4 shrink-0 rounded border-zinc-300 text-zinc-900 focus:ring-2 focus:ring-zinc-500/20 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100 ${className}`}
      />
      <span>
        <span className="block text-sm font-medium text-zinc-900 dark:text-zinc-50">{label}</span>
        {description && (
          <span className="block text-xs text-zinc-500 dark:text-zinc-400">{description}</span>
        )}
      </span>
    </label>
  );
}
