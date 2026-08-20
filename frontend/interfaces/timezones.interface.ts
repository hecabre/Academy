export interface TimezoneGroup {
  label: string;
  zones: TimezoneOption[];
}

export interface TimezoneOption {
  /** Identificador IANA que se envía al backend (ej. "America/Mexico_City"). */
  value: string;
  /** Nombre amigable que se muestra en el selector. */
  label: string;
}
