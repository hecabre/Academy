"use client";

import { useState } from "react";
import type { DangerZoneProps } from "../../../interfaces/admin.interface";

/** Sección de eliminación al final de un formulario de edición. El
 * botón pide confirmación en el mismo lugar (sin modal) antes de
 * "actuar" — aquí no hay backend detrás, solo la interfaz del gesto. */
export function DangerZone({ title, description, actionLabel }: DangerZoneProps) {
  const [confirming, setConfirming] = useState(false);

  return (
    <div className="rounded-2xl border border-red-200 bg-red-50/50 p-6 dark:border-red-900/60 dark:bg-red-950/20">
      <h3 className="text-sm font-semibold text-red-900 dark:text-red-200">{title}</h3>
      <p className="mt-1 text-sm text-red-700/80 dark:text-red-300/70">{description}</p>

      {!confirming ? (
        <button
          type="button"
          onClick={() => setConfirming(true)}
          className="mt-4 rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium text-red-700 transition-colors hover:bg-red-50 dark:border-red-800 dark:bg-zinc-900 dark:text-red-300 dark:hover:bg-red-950/40"
        >
          {actionLabel}
        </button>
      ) : (
        <div className="mt-4 flex items-center gap-3">
          <button
            type="button"
            className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-red-700"
          >
            Sí, {actionLabel.toLowerCase()}
          </button>
          <button
            type="button"
            onClick={() => setConfirming(false)}
            className="text-sm font-medium text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
          >
            Cancelar
          </button>
        </div>
      )}
    </div>
  );
}
