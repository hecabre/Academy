import { InternalAxiosRequestConfig } from "axios";

export interface RetriableRequest extends InternalAxiosRequestConfig {
  _retry?: boolean
}
