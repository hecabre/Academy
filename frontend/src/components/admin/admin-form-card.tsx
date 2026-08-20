"use client";

import Link from "next/link";
import { AdminButton } from "./admin-button";
import type { AdminFormCardProps } from "../../../interfaces/admin.interface";
import { Loading } from "../ui/loading";

/** Envoltura de las páginas "Nuevo X": tarjeta con los campos y una
 * barra de acciones fija (Cancelar / Guardar). Sin `onSubmit` real —
 * solo evita el reload nativo del formulario. */
export function AdminFormCard({ backHref, submitLabel, children, onSubmit, loading = false }: AdminFormCardProps) {
  return (
    <form
      onSubmit={onSubmit ?? ((e) => e.preventDefault())}
      className="rounded-2xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-800 dark:bg-zinc-900"
    >
      <div className="space-y-5 p-6">{children}</div>
      <div className="flex items-center justify-end gap-3 border-t border-zinc-200 px-6 py-4 dark:border-zinc-800">
        <Link
          href={backHref}
          className="rounded-lg px-4 py-2 text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
        >
          Cancelar
        </Link>
        <AdminButton type="submit" disabled={loading}>{loading ? <Loading label="Guardando..." /> : submitLabel}</AdminButton>
      </div>
    </form>
  );
}
