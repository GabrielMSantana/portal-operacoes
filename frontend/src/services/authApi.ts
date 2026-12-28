import { httpClient } from "./httpClient";

export type Usuario = {
  nm_login: string;
  nm_colaborador: string;
  nu_cpf_colaborador: string;
  nm_funcao: string;
  desc_funcao: string;
  centro_custo: string;
  email?: string | null;
  status: number;
  grupos: string[];
};

type RespostaMensagem = { status: string; mensagem: string };

export async function loginPortal(username: string, password: string) {
  const { data } = await httpClient.post<RespostaMensagem & { token: string; usuario: Usuario }>("/auth/login", {
    username,
    password,
  });
  return data;
}

export async function obterSessao() {
  const { data } = await httpClient.get<{ status: string; usuario: Usuario }>("/auth/me");
  return data;
}

export async function encerrarSessao() {
  await httpClient.post("/auth/logout");
}

export async function consultarRecuperacaoSenha(cpf: string) {
  const { data } = await httpClient.post<RespostaMensagem & { nm_login: string; email: string }>(
    "/auth/password-reset/lookup",
    { cpf },
  );
  return data;
}

export async function recuperarSenha(cpf: string) {
  const { data } = await httpClient.post<RespostaMensagem & { email_destino: string }>("/auth/password-reset", { cpf });
  return data;
}

export async function confirmarRecuperacaoSenha(payload: {
  cpf: string;
  token: string;
  nova_senha: string;
  confirmacao_nova_senha: string;
}) {
  const { data } = await httpClient.post<RespostaMensagem>("/auth/password-reset/confirm", payload);
  return data;
}

export async function alterarSenha(novaSenha: string, confirmacaoNovaSenha: string) {
  const { data } = await httpClient.post<RespostaMensagem>("/auth/change-password", {
    nova_senha: novaSenha,
    confirmacao_nova_senha: confirmacaoNovaSenha,
  });
  return data;
}

export async function alterarEmail(email: string) {
  const { data } = await httpClient.post<RespostaMensagem & { email: string }>("/auth/change-email", { email });
  return data;
}
