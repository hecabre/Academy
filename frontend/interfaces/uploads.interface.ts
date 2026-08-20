/** Respuesta de POST /api/uploads/presign/ */
export interface PresignResponse {
  id: number;
  key: string;
  upload_url: string;
}

/** Respuesta de GET /api/uploads/<id>/status/ */
export interface UploadStatusResponse {
  id: number;
  status: "pending" | "uploading" | "validating" | "confirmed" | "rejected" | "aborted";
  visibility: string;
  public_url?: string;
  detail?: string;
}

/** Body de POST /api/observability/frontend-alert/ */
export interface FrontendAlertBody {
  title: string;
  description?: string;
  priority?: "urgent" | "high" | "medium" | "low" | "none";
}
