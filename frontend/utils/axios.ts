import axios, { AxiosError } from "axios";
import { env } from "../env.local";
import { useAuthStore } from "../store/authStore";
import { RetriableRequest } from "../interfaces/axios.interface";

export const axiosClient = axios.create({
  baseURL: env.backendUrl || "http://localhost:8000/api",
  timeout: 5000,
  headers: {
    "Content-Type": "application/json",
  },
  withCredentials: true,
});

axiosClient.interceptors.request.use((config) => {
  const { accessToken } = useAuthStore.getState()
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
})

/**
 * Debido a que blacklisteamos los tokens despues de una operacion,
 * es necesario ponerlos en promesas para hacerlos asincronos.
 * Sino, llegara un token expirado y no podra hacer ninguna operacion.
 */

let refreshPromise: Promise<{ access: string, refresh: string }> | null = null

function refreshTokens() {
  if (!refreshPromise) {
    const { refreshToken, user, login } = useAuthStore.getState()
    refreshPromise = axios.post(`${env.backendUrl}/api/token/refresh/`, { refresh: refreshToken })
      .then(({data}) => {
        login(data.access, data.refresh, user)
        return data
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

axiosClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableRequest | undefined
    if(error.response?.status === 401 && original && !original._retry) {
      original._retry = true
      try {
        const { access } = await refreshTokens()
        original.headers.Authorization = `Bearer ${access}`
        return axiosClient(original)
      } catch(refreshError) {
        useAuthStore.getState().logout()
        window.location.href = "/auth/login"
        return Promise.reject(refreshError)
      }
    }
    return Promise.reject(error)
  }
)
