import { axiosClient } from "../utils/axios";
import { useState } from "react";
import { FetchResult } from "../interfaces/hooks.interface";

export const useApi = (
  route: string,
  method: "GET" | "POST" | "PUT" | "DELETE" | "PATCH"
) => {
  const [data, setData] = useState<unknown>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<unknown>(null);
  const [params, setParams] = useState<unknown>(null);
  const [body, setBody] = useState<unknown>(null);
  const [headers, setHeaders] = useState<Record<string, string> | null>(null);

  async function fetchData(payload?: unknown): Promise<FetchResult> {
    setLoading(true);
    try {
      const response = await axiosClient.request({
        method,
        url: route,
        params,
        data: payload ?? body,
        headers: headers ?? undefined,
      });
      setData(response.data);
      console.log(response.data);
      return { status: response.status, data: response.data };
    } catch (error) {
      const err = error as {
        response?: { data?: unknown };
        message?: string;
      };
      const errValue = err.response?.data || err.message;
      setError(errValue);
      return { status: 0, error: errValue };
    } finally {
      setLoading(false);
    }
  }

  return { data, loading, error, fetchData, setParams, setBody, setHeaders };
};
