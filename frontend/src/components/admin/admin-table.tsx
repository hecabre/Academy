import type { ReactNode } from "react";
import type { AdminTableProps } from "../../../interfaces/admin.interface";

/** Envoltura visual consistente para las tablas del panel: mismo borde,
 * mismo encabezado, mismo fondo en todas las secciones. Las filas se
 * pasan como children (`<tr>` de `<AdminTableRow>` o propias). */
export function AdminTable({ headers, children }: AdminTableProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <div className="overflow-x-auto">
        <table className="w-full min-w-max text-left text-sm">
          <thead>
            <tr className="border-b border-zinc-200 dark:border-zinc-800">
              {headers.map((header) => (
                <th
                  key={header}
                  scope="col"
                  className="whitespace-nowrap px-5 py-3 text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400"
                >
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">{children}</tbody>
        </table>
      </div>
    </div>
  );
}

export function AdminTableCell({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <td className={`whitespace-nowrap px-5 py-3.5 text-zinc-700 dark:text-zinc-300 ${className}`}>
      {children}
    </td>
  );
}
