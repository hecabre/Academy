import type { LoadingProps } from "../../../interfaces/loading.interface";

/** Spinner inline, pensado para meter dentro de un botón mientras
 * `loading` de `useSubmitForm`/`useApi` está en `true`. */
export function Loading({ label, className = "" }: LoadingProps) {
  return (
    <span
      role="status"
      aria-live="polite"
      className={`inline-flex items-center justify-center gap-2 ${className}`}
    >
      <svg
        className="h-4 w-4 animate-spin"
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
      >
        <circle
          className="opacity-25"
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="4"
        />
        <path
          className="opacity-75"
          fill="currentColor"
          d="M4 12a8 8 0 0 1 8-8V0C5.373 0 0 5.373 0 12h4Z"
        />
      </svg>
      {label && <span>{label}</span>}
    </span>
  );
}
