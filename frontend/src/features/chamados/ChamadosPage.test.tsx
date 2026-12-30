import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { session } from "@/lib/session";
import * as authApi from "@/services/authApi";
import * as chamadosApi from "@/services/chamadosApi";
import * as usuariosApi from "@/services/usuariosApi";
import { criarChamado, renderTela, usuario } from "@/test/fixtures";

import ChamadosPage from "./ChamadosPage";
import type { AtendimentoForm } from "./model/atendimento";
import { parseInteracoes, registrarAtendimento } from "./model/descricao";

const aguardando: AtendimentoForm = {
  etapa: "aguardando_informacoes",
  prioridade: "high",
  responsavelLogin: usuario.nm_login,
  responsavelNome: "Dev",
  plataforma: "",
  dataPrevista: "",
  passoAtual: "",
  impedimento: "Falta o arquivo",
};
const itens = [
  criarChamado({ id: 1, titulo: "Chamado aberto" }),
  criarChamado({
    id: 2,
    titulo: "Chamado em análise",
    descricao: registrarAtendimento(criarChamado().descricao, aguardando, "Dev", null).descricao,
  }),
  criarChamado({ id: 3, titulo: "Chamado encerrado", status: "closed", cpf_solicitante: "outro" }),
];

const fila = () => within(screen.getByRole("list"));

async function abrirPagina(modo_gestao = false) {
  vi.spyOn(chamadosApi, "listarChamados").mockResolvedValue({
    itens,
    resumo: { total: 3, abertos: 2, em_andamento: 0, fechados: 1 },
    modo_gestao,
  });
  renderTela(<ChamadosPage />, "/chamados");
  await screen.findByRole("button", { name: "Todos (3)" });
  return userEvent.setup();
}

describe("ChamadosPage", () => {
  beforeEach(() => {
    session.save("token-de-teste", usuario);
    vi.spyOn(authApi, "obterSessao").mockResolvedValue({ status: "sucesso", usuario });
    vi.spyOn(chamadosApi, "listarAreas").mockResolvedValue([{ id_area: 1, tp_area: "INTERNA", nm_area: "Operações" }]);
    vi.spyOn(chamadosApi, "listarPlataformas").mockResolvedValue([]);
    vi.spyOn(chamadosApi, "listarTiposSolicitacao").mockResolvedValue([
      { id_tipo_solicitacao: 1, nm_tipo_solicitacao: "Dúvida" },
    ]);
    vi.spyOn(usuariosApi, "listarUsuariosPermissoes").mockResolvedValue([]);
  });

  it("filtra a lista por situação e mostra a contagem de cada uma", async () => {
    const user = await abrirPagina();
    expect(fila().getAllByRole("listitem")).toHaveLength(3);

    await user.click(screen.getByRole("button", { name: "Em andamento (1)" }));
    expect(fila().getAllByRole("listitem")).toHaveLength(1);
    expect(fila().getByText("Chamado em análise")).toBeInTheDocument();
  });

  it("mostra a falha de carregamento", async () => {
    vi.spyOn(chamadosApi, "listarChamados").mockRejectedValue(new Error("Servidor indisponível."));
    renderTela(<ChamadosPage />);
    expect((await screen.findAllByText("Servidor indisponível.")).length).toBeGreaterThan(0);
  });

  it("registra um chamado novo pelas etapas do formulário", async () => {
    const criar = vi.spyOn(chamadosApi, "criarChamado").mockResolvedValue(criarChamado({ id: 9 }));
    const user = await abrirPagina();

    await user.click(screen.getByRole("button", { name: "Novo chamado" }));
    await user.selectOptions(screen.getByLabelText("Tipo da área"), "interna");
    await user.selectOptions(screen.getByLabelText("Área"), "Operações");
    await user.selectOptions(screen.getByLabelText("Tipo de solicitação"), "Dúvida");
    await user.type(screen.getByLabelText("Título"), "Como exportar?");
    await user.click(screen.getByRole("button", { name: "Registrar chamado" }));
    expect(criar).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText("Descrição"), "Preciso do passo a passo");
    await user.click(screen.getByRole("button", { name: "Registrar chamado" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(criar).toHaveBeenCalledWith(
      expect.objectContaining({
        titulo: "Como exportar?",
        descricao: expect.stringContaining("Preciso do passo a passo") as string,
        tipo_solicitacao: "outro",
      }),
    );
  });

  it("deixa o solicitante responder quando faltam informações", async () => {
    const atualizar = vi
      .spyOn(chamadosApi, "atualizarChamado")
      .mockImplementation(async (id, payload) => criarChamado({ id, ...payload }));
    const user = await abrirPagina();

    await user.click(fila().getByText("Chamado em análise"));
    await user.type(screen.getByLabelText("Informações para continuidade"), "Segue o arquivo");
    await user.click(screen.getByRole("button", { name: "Enviar informações" }));

    expect(await screen.findByText("Resposta do solicitante")).toBeInTheDocument();
    const [, payload] = atualizar.mock.calls[0];
    expect(parseInteracoes(payload.descricao ?? "")).toMatchObject([{ mensagem: "Segue o arquivo" }]);
  });

  it("exclui o chamado aberto só depois da confirmação", async () => {
    const excluir = vi.spyOn(chamadosApi, "excluirChamado").mockResolvedValue(undefined);
    const user = await abrirPagina();
    await user.click(fila().getByText("Chamado aberto"));
    await user.click(screen.getByRole("button", { name: "Excluir chamado" }));
    expect(excluir).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Confirmar exclusão" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(excluir).toHaveBeenCalledWith(1);
    expect(fila().queryByText("Chamado aberto")).not.toBeInTheDocument();
  });

  it("só mostra o painel de atendimento a quem a API reconhece como equipe", async () => {
    const user = await abrirPagina(true);
    await user.click(fila().getByText("Chamado aberto"));
    const painel = within(screen.getByRole("complementary", { name: "Controle do atendimento" }));

    await user.selectOptions(painel.getByLabelText("Status"), "Pausado");
    expect(painel.getByLabelText("Impedimento")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Fechar modal" }));
    await user.click(screen.getByRole("button", { name: "Solicitante" }));
    expect(fila().getAllByRole("listitem")).toHaveLength(2);
    await user.click(fila().getByText("Chamado aberto"));
    expect(screen.queryByRole("complementary", { name: "Controle do atendimento" })).not.toBeInTheDocument();
  });
});
