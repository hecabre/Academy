import { FormEvent } from "react";

/** Arma el handler de `onSubmit` de un formulario: previene el reload de
 * la página y llama a `callback` con el payload dado. Evita repetir el
 * mismo `(e) => { e.preventDefault(); submit(payload); }` en cada
 * formulario. */
export function handleSubmit<TPayload>(
  callback: (payload: TPayload) => void,
  payload: TPayload,
) {
  return (e: FormEvent) => {
    e.preventDefault();
    callback(payload);
  };
}
