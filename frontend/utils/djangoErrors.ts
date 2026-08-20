import { EXACT_ERROR_MESSAGES, FIELD_LABELS } from "../const/formErrors";

/** Traduce al español los mensajes de error que Django/DRF devuelven en
 * inglés. Los datos de traducción exacta viven en `const/formErrors.ts`;
 * aquí solo queda la lógica para mapearlos, más los patrones con
 * variables (p.ej. "at least N characters") que no encajan en un simple
 * par clave/valor porque necesitan sustituir el número capturado. */

const patterns: Array<{
  regex: RegExp;
  translate: (match: RegExpMatchArray) => string;
}> = [
  {
    regex: /^This password is too short\. It must contain at least (\d+) characters?\.$/,
    translate: (m) =>
      `Esta contraseña es demasiado corta. Debe tener al menos ${m[1]} caracteres.`,
  },
  {
    regex: /^The password is too similar to the (.+)\.$/,
    translate: (m) =>
      `La contraseña es demasiado similar a: ${translateFieldLabel(m[1]).toLowerCase()}.`,
  },
  {
    regex: /^Ensure this field has at least (\d+) characters?\.$/,
    translate: (m) => `Este campo debe tener al menos ${m[1]} caracteres.`,
  },
  {
    regex: /^Ensure this field has no more than (\d+) characters?\.$/,
    translate: (m) => `Este campo no puede tener más de ${m[1]} caracteres.`,
  },
  {
    regex: /^Request was throttled\. Expected available in (\d+) seconds?\.$/,
    translate: (m) =>
      `Se excedió el límite de solicitudes. Intenta de nuevo en ${m[1]} segundos.`,
  },
];

/** Traduce la etiqueta de un campo (p.ej. "first_name" -> "Nombre") para
 * usarla como prefijo del mensaje de error. Si no se conoce, se devuelve
 * tal cual. */
export function translateFieldLabel(field: string): string {
  const normalized = field.toLowerCase();
  return FIELD_LABELS.find((entry) => entry.key === normalized)?.value ?? field;
}

/** Traduce un mensaje de error individual de Django/DRF al español. Si no
 * coincide con ningún mensaje conocido, se devuelve tal cual (por ejemplo,
 * los mensajes que el backend ya redacta en español). */
export function translateErrorMessage(message: string): string {
  const exact = EXACT_ERROR_MESSAGES.find((entry) => entry.key === message);
  if (exact) return exact.value;

  for (const { regex, translate } of patterns) {
    const match = message.match(regex);
    if (match) return translate(match);
  }

  return message;
}
