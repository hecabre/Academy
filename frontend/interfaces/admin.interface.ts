import type { ButtonHTMLAttributes, FormEvent, InputHTMLAttributes, ReactNode } from "react";

// admin-field.tsx
export interface AdminFieldProps {
  label: string;
  htmlFor: string;
  hint?: string;
  required?: boolean;
  children: ReactNode;
}

// page-header.tsx
export interface PageHeaderProps {
  title: string;
  description?: string;
  action?: ReactNode;
  backHref?: string;
  backLabel?: string;
}

// admin-table.tsx
export interface AdminTableProps {
  headers: string[];
  children: ReactNode;
}

// status-pill.tsx
export type PillTone = "success" | "warning" | "neutral" | "info";

export interface StatusPillProps {
  label: string;
  tone?: PillTone;
}

// admin-checkbox-field.tsx
export interface AdminCheckboxFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  description?: string;
}

// upload-dropzone.tsx
export interface UploadDropzoneProps {
  id: string;
  name: string;
  accept?: string;
  label: string;
  hint: string;
}

// admin-link-button.tsx
export interface AdminLinkButtonProps {
  href: string;
  children: ReactNode;
}

// danger-zone.tsx
export interface DangerZoneProps {
  title: string;
  description: string;
  actionLabel: string;
}

// admin-form-card.tsx
export interface AdminFormCardProps {
  backHref: string;
  submitLabel: string;
  children: ReactNode;
  onSubmit?: (e: FormEvent<HTMLFormElement>) => void;
  loading?: boolean;
}

// admin-button.tsx
export type AdminButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
};

// admin-shell.tsx
export interface AdminNavItem {
  href: string;
  label: string;
  icon: ReactNode;
}

// course-form-fields.tsx
export interface CourseFormDefaults {
  title?: string;
  slug?: string;
  short_description?: string;
  description?: string;
  category?: string;
  level?: string;
  status?: string;
  price?: string;
  is_presential?: boolean;
  presential_price?: string;
  presential_capacity?: string;
  location?: string;
  location_link?: string;
  is_live?: boolean;
  live_price?: string;
  live_capacity?: string;
  is_one_day_event?: boolean;
}

// admin/courses/new — payload real de POST /api/courses/admin/courses/
export interface CoursePayload {
  title: FormDataEntryValue | null;
  slug: FormDataEntryValue | null;
  short_description: FormDataEntryValue | null;
  description: FormDataEntryValue | null;
  thumbnail?: number;
  categories: number[];
  level: FormDataEntryValue | null;
  status: FormDataEntryValue | null;
  price: FormDataEntryValue | null;
  is_presential: boolean;
  presential_price: FormDataEntryValue | null;
  presential_capacity: FormDataEntryValue | null;
  location: FormDataEntryValue | null;
  location_link: FormDataEntryValue | null;
  is_live: boolean;
  live_price: FormDataEntryValue | null;
  live_capacity: FormDataEntryValue | null;
  is_one_day_event: boolean;
}

// category-form-fields.tsx
export interface CategoryFormDefaults {
  name?: string;
  slug?: string;
  description?: string;
}

// material-form-fields.tsx
export interface MaterialFormDefaults {
  name?: string;
  course?: string;
}

// lesson-form-fields.tsx
export interface LessonFormDefaults {
  module?: string;
  title?: string;
  order?: string;
}
