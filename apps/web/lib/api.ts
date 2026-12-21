import { API_BASE } from "./config";
import { z } from "zod";

const jsonHeaders = { "Content-Type": "application/json" };

export type ApiBody = object | string | number | boolean | null | undefined;

export interface ApiClientOptions extends RequestInit {
  withCredentials?: boolean;
  baseURL?: string;
}

export class ApiError extends Error {
  status: number;
  detail?: string;

  constructor(message: string, status: number, detail?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function isApiError(error: unknown): error is ApiError {
  return (
    error instanceof ApiError ||
    (typeof error === "object" &&
      error !== null &&
      "status" in error &&
      typeof (error as { status: unknown }).status === "number")
  );
}

export function getErrorStatus(error: unknown): number {
  return isApiError(error) ? error.status : 0;
}

export function getErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message) return error.message;
  if (typeof error === "object" && error !== null) {
    const record = error as {
      detail?: string;
      message?: string;
      response?: { data?: { detail?: string } };
    };
    return record.response?.data?.detail || record.detail || record.message || fallback;
  }
  return fallback;
}

function validateData<T>(
  data: unknown,
  schema: z.ZodType<T>,
  path: string,
  method = "GET"
): T {
  const result = schema.safeParse(data);
  if (!result.success) {
    const errMsg = `Dữ liệu từ máy chủ không đúng định dạng tại đường dẫn: ${path}`;
    console.error(`[API Validation Error] ${method} ${path}`, result.error.format());

    if (typeof window !== "undefined") {
      import("sonner")
        .then(({ toast }) => {
          toast.error(errMsg);
        })
        .catch(() => {
          /* ignore toast load error */
        });
    }

    throw new Error(errMsg);
  }
  return result.data;
}

function parseErrorDetail(body: unknown): string | undefined {
  if (!body || typeof body !== "object" || !("detail" in body)) return undefined;
  const detail = (body as { detail: unknown }).detail;
  if (!detail) return undefined;
  if (typeof detail === "object" && detail !== null) {
    const maybeErr = (detail as { error?: unknown }).error;
    return typeof maybeErr === "string" ? maybeErr : JSON.stringify(detail);
  }
  return String(detail);
}

async function buildApiError(res: Response): Promise<ApiError> {
  let detail = res.statusText;
  try {
    const body: unknown = await res.json();
    const parsedDetail = parseErrorDetail(body);
    if (parsedDetail) detail = parsedDetail;
  } catch {
    /* ignore */
  }
  return new ApiError(detail || `HTTP ${res.status}`, res.status, detail);
}

export async function apiFetch(
  path: string,
  init?: RequestInit
): Promise<Response> {
  const url = path.startsWith("http") ? path : `${API_BASE}${path}`;
  return fetch(url, {
    credentials: "include",
    ...init,
  });
}

export async function apiJson<T>(
  path: string,
  init?: RequestInit,
  schema?: z.ZodType<T>
): Promise<T> {
  const res = await apiFetch(path, init);
  if (!res.ok) {
    throw await buildApiError(res);
  }

  const data: unknown = await res.json();
  if (schema) {
    return validateData<T>(data, schema, path, init?.method || "GET");
  }
  return data as T;
}

export function apiPostJson<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiJson<T>(
    path,
    {
      method: "POST",
      headers: jsonHeaders,
      body: JSON.stringify(body),
    },
    schema
  );
}

export function apiPatchJson<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiJson<T>(
    path,
    {
      method: "PATCH",
      headers: jsonHeaders,
      body: JSON.stringify(body),
    },
    schema
  );
}

// Aliases and helpers for validation compatibility
export function apiGet<T>(
  path: string,
  schema?: z.ZodType<T>,
  init?: RequestInit
): Promise<T> {
  return apiJson<T>(path, init, schema);
}

export function apiPost<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiPostJson<T>(path, body, schema);
}

export function apiPatch<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiPatchJson<T>(path, body, schema);
}

export function apiPutJson<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiJson<T>(
    path,
    {
      method: "PUT",
      headers: jsonHeaders,
      body: JSON.stringify(body),
    },
    schema
  );
}

export function apiPut<T>(
  path: string,
  body: ApiBody,
  schema?: z.ZodType<T>
): Promise<T> {
  return apiPutJson<T>(path, body, schema);
}

function isZodSchema<T>(value: unknown): value is z.ZodType<T> {
  return (
    value instanceof z.ZodType ||
    (typeof value === "object" &&
      value !== null &&
      "safeParse" in value &&
      typeof (value as { safeParse: unknown }).safeParse === "function")
  );
}

function parseClientArgs<T>(
  arg3: z.ZodType<T> | ApiClientOptions | undefined,
  arg4: ApiClientOptions | undefined
): { schema?: z.ZodType<T>; options?: ApiClientOptions } {
  if (isZodSchema<T>(arg3)) {
    return { schema: arg3, options: arg4 };
  }
  return {
    schema: isZodSchema<T>(arg4) ? arg4 : undefined,
    options: arg3,
  };
}

// Polyfill for apiClient backward compatibility
export const apiClient = {
  delete: async <T = unknown>(
    path: string,
    schema?: z.ZodType<T>
  ): Promise<{ data: T }> => {
    const res = await apiFetch(path, { method: "DELETE" });
    if (!res.ok) {
      throw await buildApiError(res);
    }
    let data: unknown;
    try {
      data = await res.json();
    } catch {
      data = {};
    }

    if (schema) {
      return { data: validateData<T>(data, schema, path, "DELETE") };
    }
    return { data: data as T };
  },

  put: async <T = unknown>(
    path: string,
    body?: ApiBody,
    arg3?: z.ZodType<T> | ApiClientOptions,
    arg4?: ApiClientOptions
  ): Promise<{ data: T }> => {
    const { schema, options } = parseClientArgs(arg3, arg4);
    const isJson =
      body !== null &&
      typeof body === "object" &&
      !(typeof Blob !== "undefined" && body instanceof Blob);

    const headers: Record<string, string> = {
      ...(options?.headers as Record<string, string>),
    };
    if (isJson && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    const init: RequestInit = {
      method: "PUT",
      headers,
      body: isJson ? JSON.stringify(body) : (body as BodyInit | null),
    };

    if (options?.withCredentials === false) {
      init.credentials = "omit";
    }

    const res = await apiFetch(path, init);
    if (!res.ok) {
      throw await buildApiError(res);
    }

    let data: unknown;
    try {
      data = await res.json();
    } catch {
      data = {};
    }

    if (schema) {
      return { data: validateData<T>(data, schema, path, "PUT") };
    }
    return { data: data as T };
  },

  post: async <T = unknown>(
    path: string,
    body?: ApiBody,
    arg3?: z.ZodType<T> | ApiClientOptions,
    arg4?: ApiClientOptions
  ): Promise<{ data: T }> => {
    const { schema, options } = parseClientArgs(arg3, arg4);
    const isJson =
      body !== null &&
      typeof body === "object" &&
      !(typeof FormData !== "undefined" && body instanceof FormData) &&
      !(typeof Blob !== "undefined" && body instanceof Blob);

    const headers: Record<string, string> = {
      ...(options?.headers as Record<string, string>),
    };
    if (isJson && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    const init: RequestInit = {
      method: "POST",
      headers,
      body: isJson ? JSON.stringify(body) : (body as BodyInit | null),
    };

    const res = await apiFetch(path, init);
    if (!res.ok) {
      throw await buildApiError(res);
    }

    let data: unknown;
    try {
      data = await res.json();
    } catch {
      data = {};
    }

    if (schema) {
      return { data: validateData<T>(data, schema, path, "POST") };
    }
    return { data: data as T };
  },
};
