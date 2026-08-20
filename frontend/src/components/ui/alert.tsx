"use client";

import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import type { AlertType, AlertProps } from "../../../interfaces/alert.interface";

const defaultDuration: Record<AlertType, number> = {
  success: 4000,
  info: 5000,
  warning: 6000,
  error: 0,
};

const containerStyles: Record<AlertType, string> = {
  success:
    "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/90 dark:text-emerald-200",
  error:
    "border-red-200 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950/90 dark:text-red-200",
  warning:
    "border-orange-200 bg-orange-50 text-orange-800 dark:border-orange-800 dark:bg-orange-950/90 dark:text-orange-200",
  info:
    "border-blue-200 bg-blue-50 text-blue-800 dark:border-blue-800 dark:bg-blue-950/90 dark:text-blue-200",
};

const icons: Record<AlertType, ReactNode> = {
  success: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" />
      <path d="m9 12 2 2 4-4" />
    </svg>
  ),
  error: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" />
      <path d="M12 8v4" />
      <path d="M12 16h.01" />
    </svg>
  ),
  warning: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5"
      aria-hidden="true"
    >
      <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
    </svg>
  ),
  info: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" />
      <path d="M12 16v-4" />
      <path d="M12 8h.01" />
    </svg>
  ),
};

export function Alert({
  message,
  type = "info",
  title,
  children,
  duration,
  onClose,
}: AlertProps) {
  const [closing, setClosing] = useState(false);
  const durationMs = duration ?? defaultDuration[type];
  const isAnnouncement = type === "success" || type === "info";

  useEffect(() => {
    if (!durationMs || !onClose) return;
    const timer = setTimeout(() => setClosing(true), durationMs);
    return () => clearTimeout(timer);
  }, [durationMs, onClose]);

  useEffect(() => {
    if (!closing) return;
    const timer = setTimeout(() => onClose?.(), 200);
    return () => clearTimeout(timer);
  }, [closing, onClose]);

  function close() {
    if (!onClose) return;
    setClosing(true);
  }

  return (
    <div
      role={isAnnouncement ? "status" : "alert"}
      aria-live={isAnnouncement ? "polite" : "assertive"}
      className={`${
        closing ? "toast-exit" : "toast-enter"
      } fixed inset-x-4 top-4 z-50 flex items-start gap-3 rounded-xl border p-4 shadow-lg shadow-black/10 sm:inset-x-auto sm:right-4 sm:w-96 ${containerStyles[type]}`}
    >
      <span className="mt-px shrink-0">{icons[type]}</span>
      <div className="min-w-0 flex-1 space-y-1">
        {title ? <p className="text-sm font-semibold">{title}</p> : null}
        {message ? <p className="text-sm leading-relaxed">{message}</p> : null}
        {children ? (
          <div className="text-sm leading-relaxed">{children}</div>
        ) : null}
      </div>
      <button
        type="button"
        onClick={close}
        aria-label="Cerrar notificación"
        className="shrink-0 rounded-md p-1 opacity-60 transition hover:opacity-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-current"
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          className="h-4 w-4"
          aria-hidden="true"
        >
          <path d="M18 6 6 18" />
          <path d="m6 6 12 12" />
        </svg>
      </button>
    </div>
  );
}
