import type { ReactNode } from "react";

export type AlertType = "success" | "error" | "warning" | "info";

export interface AlertProps {
  message?: string;
  type?: AlertType;
  title?: string;
  children?: ReactNode;
  /** Milisegundos antes de cerrarse sola. 0 la deja visible hasta cerrarla. */
  duration?: number;
  /** Se llama al cerrar la notificación (por tiempo o por botón). */
  onClose?: () => void;
}
