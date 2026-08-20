import Link from "next/link";
import type { AdminLinkButtonProps } from "../../../interfaces/admin.interface";

/** Misma apariencia que `AdminButton`, pero para navegar (ej. "+ Nuevo
 * curso" → /admin/courses/new) en vez de enviar un formulario. */
export function AdminLinkButton({ href, children }: AdminLinkButtonProps) {
  return (
    <Link
      href={href}
      className="inline-flex items-center gap-2 rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
    >
      {children}
    </Link>
  );
}
