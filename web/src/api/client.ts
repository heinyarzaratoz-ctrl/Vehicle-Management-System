import axios from "axios";

const AUTH_TOKEN_KEY = "vms_token";
const AUTH_USER_KEY = "vms_user";
const AUTH_UNAUTHORIZED_EVENT = "vms:auth:unauthorized";
const publicEndpoints = ["/api/auth/login", "/api/auth/register"];

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"
});

function isPublicEndpoint(url?: string) {
  return publicEndpoints.some((publicUrl) => url?.includes(publicUrl));
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(AUTH_TOKEN_KEY);

  if (token && !isPublicEndpoint(config.url)) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url as string | undefined;
    if (status === 401 && !isPublicEndpoint(url)) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
      window.dispatchEvent(new Event(AUTH_UNAUTHORIZED_EVENT));
    }
    return Promise.reject(error);
  }
);

export default api;
export { AUTH_TOKEN_KEY, AUTH_UNAUTHORIZED_EVENT, AUTH_USER_KEY };
