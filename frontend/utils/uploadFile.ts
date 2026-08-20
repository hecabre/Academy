import axios from "axios"
import { axiosClient } from "./axios"
import { FrontendAlertBody, PresignResponse, UploadStatusResponse } from "../interfaces/uploads.interface"

export async function uploadFile(file: File, folder: "courses" | "avatars" | "materials" = "courses"): Promise<number>{
  /**
   * IMPORTANTE
   * EN ESTE CASO SE USA EL AXIOS CLIENT PORQUE LA PETICION LLEVA EL
   * HEADER DE AUTENTICACION. CUANDO NO LLEVA EL HEADER USAMOS AXIOS SIMPLEMENTE
   */
  const { data: presign } = await axiosClient.post<PresignResponse>(`/api/uploads/presign/`, {
    filename: file.name,
    content_type: file.type,
    size: file.size,
    folder,
    visibility: "public",
  })
  /**
   * SE SUBE EL ARCHIVO CON AXIOS PORQUE ESTA URL VIENE FIRMADA
   * CON LAS CLAVES DE AUTENTICACION DE R2
   */
  await axios.put(presign.upload_url, file, {
    headers: {
      "Content-Type": file.type,
    },
  })

  // SE CONFIRMA LA SUBIDA PARA QUE EL BACKEND DISPARE LA VALIDACIÓN
  await axiosClient.post(`/api/uploads/confirm/`, {
    id: presign.id,
  })
  return pullUploadReady(presign.id, file.name)
}

async function pullUploadReady(id: number, fileName: string, attemps: number = 20, delayMs = 1500): Promise<number> {
  for (let i = 0; i < attemps; i++) {
    const { data: video } = await axiosClient.get<UploadStatusResponse>(`/api/uploads/${id}/status/`)
    if (video.status === "confirmed") return id
    if (video.status === "rejected" || video.status === "aborted") throw new Error("El archivo no pudo subirse");
    await new Promise((resolve) => setTimeout(resolve, delayMs))
  }

  // Se agotaron los intentos sin que el archivo terminara de validarse:
  // esto no lo puede resolver quien está usando el panel, así que se
  // manda como alerta en vez de quedarse solo como un error en pantalla.
  await notifyUploadStuck(id, fileName)
  throw new Error("El archivo esta tardando demasiado en subirse")
}

async function notifyUploadStuck(id: number, fileName: string) {
  const body: FrontendAlertBody = {
    title: `Subida atorada — Upload #${id} (${fileName})`,
    description: `El archivo "${fileName}" (upload #${id}) no terminó de validarse después de varios intentos de consulta. Revisar el estado en /api/uploads/${id}/status/ y los logs de Celery.`,
    priority: "high",
  }
  try {
    await axiosClient.post("/api/observability/frontend-alert/", body)
  } catch (err) {
    // Si ni la alerta se pudo mandar, al menos que quede en la consola:
    // no relanzamos porque el error real (timeout de la subida) ya se
    // le muestra al usuario justo después de esta función.
    console.error("[uploadFile] no se pudo mandar la alerta de subida atorada", err)
  }
}
