import type { AdminButtonProps } from "../../../interfaces/admin.interface";

const VARIANT_STYLES = {
  primary:
    "bg-zinc-900 text-white hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300",
  secondary:
    "border border-zinc-300 bg-white text-zinc-700 hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:bg-zinc-800",
};

/** Botón consistente para el panel: mismos radios/paddings que el resto
 * del proyecto ("Guardar" en `profile/me`), sin lógica propia —
 * `onClick`/`type` se conectan desde donde se use. */
export function AdminButton({ variant = "primary", className = "", ...props }: AdminButtonProps) {
  return (
    <button
      {...props}
      className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${VARIANT_STYLES[variant]} ${className}`}
    />
  );
}
