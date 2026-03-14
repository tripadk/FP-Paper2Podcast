const RAW_BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

const API_V1_PREFIX = "/api/v1";

function stripTrailingSlash(value: string): string {
  return value.replace(/\/+$/, "");
}

function normalizePath(path: string): string {
  if (!path.startsWith("/")) {
    return `/${path}`;
  }
  return path;
}

const BACKEND_BASE = stripTrailingSlash(RAW_BACKEND_URL);
const BASE_HAS_API_V1 = BACKEND_BASE.endsWith(API_V1_PREFIX);

export function backendApiUrl(path: string): string {
  const normalizedPath = normalizePath(path);
  const apiPath = normalizedPath.startsWith(`${API_V1_PREFIX}/`)
    ? normalizedPath
    : `${API_V1_PREFIX}${normalizedPath}`;

  if (BASE_HAS_API_V1) {
    return `${BACKEND_BASE}${apiPath.replace(API_V1_PREFIX, "")}`;
  }
  return `${BACKEND_BASE}${apiPath}`;
}

export function backendAssetUrl(path: string): string {
  const normalizedPath = normalizePath(path);
  if (BASE_HAS_API_V1 && normalizedPath.startsWith(`${API_V1_PREFIX}/`)) {
    return `${BACKEND_BASE}${normalizedPath.replace(API_V1_PREFIX, "")}`;
  }
  return `${BACKEND_BASE}${normalizedPath}`;
}
