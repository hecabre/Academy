"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { useFormErrorsStore } from "../../../store/formErrorsStore";
import { translateErrorMessage, translateFieldLabel } from "../../../utils/djangoErrors";

/** Campos cuyo mensaje no necesita prefijo (no describen un campo del
 * formulario, sino un error general de la petición). */
const UNLABELED_FIELDS = new Set(["detail", "non_field_errors"]);

/** Se monta una sola vez en el layout raíz: lee los errores del store
 * global y los pinta, sin importar bajo qué ruta se hayan disparado. */
export function FormErrorAlerts() {
  const pathname = usePathname();
  const clientError = useFormErrorsStore((state) => state.clientError);
  const serverError = useFormErrorsStore((state) => state.serverError);
  const setClientError = useFormErrorsStore((state) => state.setClientError);
  const setServerError = useFormErrorsStore((state) => state.setServerError);
  const clearErrors = useFormErrorsStore((state) => state.clearErrors);

  // Un error de una ruta no debe seguir visible al navegar a otra.
  useEffect(() => {
    clearErrors();
  }, [pathname, clearErrors]);

  return (
    <>
      {clientError && (
        <Alert
          type="error"
          message={clientError}
          onClose={() => setClientError(null)}
        />
      )}

      {serverError && (
        <Alert
          type="error"
          title="Por favor, corrige lo siguiente:"
          onClose={() => setServerError(null)}
        >
          {typeof serverError === "string" ? (
            <p>{translateErrorMessage(serverError)}</p>
          ) : (
            <ul className="list-inside list-disc space-y-1">
              {Object.entries(serverError as Record<string, unknown>).map(
                ([field, messages]) => {
                  const label = UNLABELED_FIELDS.has(field)
                    ? null
                    : translateFieldLabel(field);
                  const values = Array.isArray(messages)
                    ? messages
                    : [messages];

                  return values.map((msg, index) => (
                    <li key={`${field}-${index}`}>
                      {label && (
                        <strong className="font-medium">{label}: </strong>
                      )}
                      {translateErrorMessage(String(msg))}
                    </li>
                  ));
                },
              )}
            </ul>
          )}
        </Alert>
      )}
    </>
  );
}
