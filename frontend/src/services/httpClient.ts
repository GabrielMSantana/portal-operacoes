import axios from "axios";

import { session } from "@/lib/session";

const APP_BASE_PATH = import.meta.env.BASE_URL.replace(/\/$/, "");
const SESSAO_EXPIRADA = "Sessão expirada. Faça login novamente.";

type ApiErrorPayload = { mensagem?: unknown; detail?: unknown };

export const httpClient = axios.create({ baseURL: "/api" });

export const navigation = {
  replace: (path: string) => window.location.replace(path),
};

function extractApiMessage(data: unknown) {
  if (!data || typeof data !== "object") return "";
  const { mensagem, detail } = data as ApiErrorPayload;
  if (typeof mensagem === "string" && mensagem) return mensagem;
  return typeof detail === "string" ? detail : "";
}

export function getApiError(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) return extractApiMessage(error.response?.data) || fallback;
  return error instanceof Error ? error.message : fallback;
}

function redirectToLogin(message: string) {
  session.clear();
  session.setRedirectMessage(message);
  const loginPath = `${APP_BASE_PATH}/login`;
  if (window.location.pathname !== loginPath) {
    navigation.replace(loginPath);
  }
}

httpClient.interceptors.request.use((config) => {
  const token = session.getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

httpClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    // Sem token, o 401 é uma credencial recusada no login: a própria tela trata.
    if (axios.isAxiosError(error) && error.response?.status === 401 && session.getToken()) {
      redirectToLogin(extractApiMessage(error.response.data) || SESSAO_EXPIRADA);
    }
    return Promise.reject(error);
  },
);
