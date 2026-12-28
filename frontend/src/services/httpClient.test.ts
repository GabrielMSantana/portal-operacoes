import { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { session } from "@/lib/session";

import { getApiError, httpClient, navigation } from "./httpClient";

function responder(status: number, data: unknown) {
  const recebidos: InternalAxiosRequestConfig[] = [];
  httpClient.defaults.adapter = async (config) => {
    recebidos.push(config);
    const response = { status, data, config, headers: {}, statusText: "" } as AxiosResponse;
    if (status < 400) return response;
    throw new AxiosError("falha", undefined, config, null, response);
  };
  return recebidos;
}

describe("httpClient", () => {
  beforeEach(() => {
    vi.spyOn(navigation, "replace").mockImplementation(() => undefined);
  });

  it("envia o token da sessão", async () => {
    session.save("token-de-teste", {});
    const recebidos = responder(200, {});
    await httpClient.get("/chamados");
    expect(recebidos[0].headers.Authorization).toBe("Bearer token-de-teste");
  });

  it("limpa a sessão e volta ao login quando o token expira", async () => {
    session.save("token-de-teste", {});
    responder(401, { mensagem: "Sessão encerrada em outro dispositivo." });

    await expect(httpClient.get("/chamados")).rejects.toBeInstanceOf(AxiosError);

    expect(session.hasStoredSession()).toBe(false);
    expect(session.getRedirectMessage()).toBe("Sessão encerrada em outro dispositivo.");
    expect(navigation.replace).toHaveBeenCalledWith("/login");
  });

  it("não redireciona quando o 401 é uma senha recusada", async () => {
    responder(401, { mensagem: "Credenciais inválidas." });
    await expect(httpClient.post("/auth/login")).rejects.toBeInstanceOf(AxiosError);
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it("mantém a sessão em 403", async () => {
    session.save("token-de-teste", {});
    responder(403, { mensagem: "Sem permissão." });
    await expect(httpClient.get("/agenda/notas")).rejects.toBeInstanceOf(AxiosError);
    expect(session.hasStoredSession()).toBe(true);
  });
});

describe("getApiError", () => {
  it("prefere a mensagem da API e usa o texto padrão no resto", async () => {
    responder(400, { mensagem: "Período inválido." });
    const erro = await httpClient.get("/emails/dashboard").catch((error: unknown) => error);
    expect(getApiError(erro, "padrão")).toBe("Período inválido.");

    responder(502, "<html>Bad gateway</html>");
    const semCorpo = await httpClient.get("/emails/dashboard").catch((error: unknown) => error);
    expect(getApiError(semCorpo, "padrão")).toBe("padrão");
  });
});
