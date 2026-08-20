import { TimezoneGroup } from "../interfaces/timezones.interface";

/** Zonas horarias disponibles en el selector del perfil. Deben ser
 * nombres IANA válidos, que es lo que valida el backend en
 * `backend/users/models.py` (validate_timezone). */

export const TIMEZONE_GROUPS: TimezoneGroup[] = [
  {
    label: "Estados Unidos",
    zones: [
      { value: "America/New_York", label: "Nueva York (Este)" },
      { value: "America/Chicago", label: "Chicago (Centro)" },
      { value: "America/Denver", label: "Denver (Montaña)" },
      { value: "America/Phoenix", label: "Phoenix (Arizona)" },
      { value: "America/Los_Angeles", label: "Los Ángeles (Pacífico)" },
      { value: "America/Anchorage", label: "Anchorage (Alaska)" },
      { value: "Pacific/Honolulu", label: "Honolulu (Hawái)" },
    ],
  },
  {
    label: "México",
    zones: [
      { value: "America/Mexico_City", label: "Ciudad de México" },
      { value: "America/Monterrey", label: "Monterrey" },
      { value: "America/Cancun", label: "Cancún" },
      { value: "America/Hermosillo", label: "Hermosillo" },
      { value: "America/Tijuana", label: "Tijuana" },
      { value: "America/Mazatlan", label: "Mazatlán" },
    ],
  },
  {
    label: "Centroamérica y Caribe",
    zones: [
      { value: "America/Guatemala", label: "Guatemala" },
      { value: "America/Belize", label: "Belice" },
      { value: "America/El_Salvador", label: "El Salvador" },
      { value: "America/Tegucigalpa", label: "Tegucigalpa (Honduras)" },
      { value: "America/Managua", label: "Managua (Nicaragua)" },
      { value: "America/Costa_Rica", label: "Costa Rica" },
      { value: "America/Bogota", label: "Bogotá (Colombia)" },
      { value: "America/Panama", label: "Panamá" },
      { value: "America/Havana", label: "La Habana (Cuba)" },
      { value: "America/Port-au-Prince", label: "Puerto Príncipe (Haití)" },
      { value: "America/Santo_Domingo", label: "Santo Domingo (Rep. Dominicana)" },
      { value: "America/Puerto_Rico", label: "Puerto Rico" },
    ],
  },
  {
    label: "Sudamérica",
    zones: [
      { value: "America/Caracas", label: "Caracas (Venezuela)" },
      { value: "America/Guayaquil", label: "Guayaquil (Ecuador)" },
      { value: "America/Lima", label: "Lima (Perú)" },
      { value: "America/La_Paz", label: "La Paz (Bolivia)" },
      { value: "America/Santiago", label: "Santiago (Chile)" },
      { value: "America/Asuncion", label: "Asunción (Paraguay)" },
      { value: "America/Argentina/Buenos_Aires", label: "Buenos Aires (Argentina)" },
      { value: "America/Montevideo", label: "Montevideo (Uruguay)" },
      { value: "America/Sao_Paulo", label: "São Paulo (Brasil)" },
      { value: "America/Manaus", label: "Manaos (Brasil)" },
      { value: "America/Rio_Branco", label: "Río Branco (Brasil)" },
      { value: "Pacific/Galapagos", label: "Galápagos (Ecuador)" },
    ],
  },
];
