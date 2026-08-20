import { ErrorEntry } from "../interfaces/formErrors.interface";

/** Mensajes de error que Django/DRF devuelve en inglés (el backend corre
 * con `LANGUAGE_CODE = 'en-us'`), con su traducción exacta al español. Los
 * mensajes que el propio backend ya redacta en español (ver
 * `users/serializers.py`) no están aquí, así que pasan sin cambios. */
export const EXACT_ERROR_MESSAGES: ErrorEntry[] = [
  { key: "This field is required.", value: "Este campo es obligatorio." },
  { key: "This field may not be blank.", value: "Este campo no puede estar vacío." },
  { key: "This field may not be null.", value: "Este campo no puede ser nulo." },
  { key: "Enter a valid email address.", value: "Ingresa un correo electrónico válido." },
  { key: "This password is too common.", value: "Esta contraseña es demasiado común." },
  {
    key: "This password is entirely numeric.",
    value: "Esta contraseña no puede ser completamente numérica.",
  },
  {
    key: "No active account found with the given credentials",
    value: "No se encontró una cuenta activa con esas credenciales.",
  },
  {
    key: "No active account found with the given credentials.",
    value: "No se encontró una cuenta activa con esas credenciales.",
  },
  { key: "Token is invalid or expired", value: "El token es inválido o expiró." },
  {
    key: "Given token not valid for any token type",
    value: "El token proporcionado no es válido.",
  },
  {
    key: "Authentication credentials were not provided.",
    value: "No se proporcionaron credenciales de autenticación.",
  },
  {
    key: "You do not have permission to perform this action.",
    value: "No tienes permiso para realizar esta acción.",
  },
  { key: "Not found.", value: "No encontrado." },
  { key: "Invalid token.", value: "Token inválido." },
  { key: "Malformed request.", value: "Solicitud incorrecta." },
];

/** Etiqueta en español de cada campo de formulario (p.ej. "first_name" ->
 * "Nombre"), usada como prefijo del mensaje de error. La clave siempre va
 * en minúsculas. */
export const FIELD_LABELS: ErrorEntry[] = [
  { key: "email", value: "Correo electrónico" },
  { key: "email address", value: "Correo electrónico" },
  { key: "password", value: "Contraseña" },
  { key: "new_password", value: "Nueva contraseña" },
  { key: "first_name", value: "Nombre" },
  { key: "first name", value: "Nombre" },
  { key: "last_name", value: "Apellido" },
  { key: "last name", value: "Apellido" },
  { key: "phone", value: "Teléfono" },
  { key: "timezone", value: "Zona horaria" },
  { key: "code", value: "Código" },
];
