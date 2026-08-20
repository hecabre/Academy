import type { AdminFieldProps } from "../../../interfaces/admin.interface";

/** Layout de campo consistente para los formularios del panel: mismas
 * clases de label/hint que ya usa `profile/me` y los formularios de
 * auth. Solo estructura — el control (`AdminInput`/`AdminSelect`/...)
 * se pasa como children. */
export function AdminField({ label, htmlFor, hint, required, children }: AdminFieldProps) {
  return (
    <div>
      <label htmlFor={htmlFor} className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">
        {label}
        {required && <span className="text-red-500"> *</span>}
      </label>
      <div className="mt-1">{children}</div>
      {hint && <p className="mt-1.5 text-xs text-zinc-500 dark:text-zinc-400">{hint}</p>}
    </div>
  );
}
