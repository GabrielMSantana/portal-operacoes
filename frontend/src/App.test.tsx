import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { session } from "@/lib/session";
import * as authApi from "@/services/authApi";
import * as chamadosApi from "@/services/chamadosApi";
import { usuario } from "@/test/fixtures";

import App from "./App";

function abrir(rota: string) {
  render(
    <MemoryRouter initialEntries={[rota]}>
      <App />
    </MemoryRouter>,
  );
}

async function entrar() {
  const user = userEvent.setup();
  await user.type(await screen.findByLabelText("Login"), "pessoa.teste");
  await user.type(screen.getByLabelText("Senha"), "senha-de-teste");
  await user.click(screen.getByRole("button", { name: "Entrar" }));
  return user;
}

describe("acesso ao portal", () => {
  beforeEach(() => {
    vi.spyOn(chamadosApi, "listarChamados").mockResolvedValue({
      itens: [],
      resumo: { total: 0, abertos: 0, em_andamento: 0, fechados: 0 },
      modo_gestao: false,
    });
  });

  it("leva ao login, autentica e mostra só os módulos liberados", async () => {
    vi.spyOn(authApi, "loginPortal").mockResolvedValue({
      status: "sucesso",
      mensagem: "",
      token: "token-de-teste",
      usuario,
    });
    abrir("/chamados");
    await entrar();

    const menu = await screen.findByRole("navigation");
    expect(menu).toHaveTextContent("Chamados");
    expect(menu).not.toHaveTextContent("Permissões");
    expect(menu).not.toHaveTextContent("Agenda");
    expect(session.getToken()).toBe("token-de-teste");
  });

  it("mostra a mensagem do servidor quando a senha é recusada", async () => {
    vi.spyOn(authApi, "loginPortal").mockRejectedValue(new Error("Credenciais inválidas."));
    abrir("/login");
    await entrar();

    expect(await screen.findByRole("alert")).toHaveTextContent("Credenciais inválidas.");
    expect(session.getToken()).toBeNull();
    expect(screen.getByRole("button", { name: "Entrar" })).toBeEnabled();
  });

  it("mantém o aviso de sessão expirada até a próxima tentativa de entrar", async () => {
    session.setRedirectMessage("Sessão expirada. Faça login novamente.");
    vi.spyOn(authApi, "loginPortal").mockRejectedValue(new Error("Credenciais inválidas."));
    abrir("/login");
    expect(await screen.findByRole("alert")).toHaveTextContent("Sessão expirada");
    expect(session.getRedirectMessage()).not.toBe("");

    await entrar();
    expect(await screen.findByRole("alert")).toHaveTextContent("Credenciais inválidas.");
    expect(session.getRedirectMessage()).toBe("");
  });

  it("abre um módulo pela central de comandos, sem exigir acento nem o nome exato", async () => {
    session.save("token-de-teste", usuario);
    vi.spyOn(authApi, "obterSessao").mockResolvedValue({ status: "sucesso", usuario });
    abrir("/");
    const user = userEvent.setup();
    await screen.findByRole("navigation");

    await user.keyboard("{Control>}k{/Control}");
    await user.type(await screen.findByLabelText("Pesquisar"), "seguranca{Enter}");
    expect(await screen.findByRole("heading", { name: "Perfil do usuário" })).toBeInTheDocument();
  });

  it("explica a volta ao login quando o servidor não responde ao validar a sessão", async () => {
    session.save("token-de-teste", usuario);
    vi.spyOn(authApi, "obterSessao").mockRejectedValue(new Error("Network Error"));
    abrir("/");

    expect(await screen.findByRole("alert")).toHaveTextContent("Não foi possível validar a sessão");
    expect(session.getToken()).toBeNull();
  });

  it("restaura a sessão gravada, bloqueia rota sem permissão e encerra ao sair", async () => {
    session.save("token-de-teste", usuario);
    vi.spyOn(authApi, "obterSessao").mockResolvedValue({ status: "sucesso", usuario });
    vi.spyOn(authApi, "encerrarSessao").mockResolvedValue(undefined);
    abrir("/permissoes");

    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Pessoa de Teste/ }));
    expect(screen.queryByText("Permissões de usuários")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Sair" }));

    expect(await screen.findByLabelText("Login")).toBeInTheDocument();
    expect(session.getToken()).toBeNull();
  });
});
