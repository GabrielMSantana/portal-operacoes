import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { toDateInput } from "@/lib/dates";
import * as agendaApi from "@/services/agendaApi";
import { criarVisita, renderTela } from "@/test/fixtures";

import AgendaPage from "./AgendaPage";

const visita = criarVisita({
  id: 5,
  date: toDateInput(),
  pendencias: [{ id: 8, descricao: "Enviar a base", status_pendencia: "PENDENTE" }],
});

async function abrirDetalhe() {
  renderTela(<AgendaPage />);
  const user = userEvent.setup();
  const doDia = (await screen.findByRole("heading", { name: "Agenda de visitas" })).ownerDocument.body;
  const [cartao] = await within(doDia).findAllByRole("button", { name: /Carteira Alfa/ });
  await user.click(cartao);
  return user;
}

describe("AgendaPage", () => {
  beforeEach(() => {
    vi.spyOn(agendaApi, "listarVisitas").mockResolvedValue([visita]);
    vi.spyOn(agendaApi, "listarPendenciasAbertas").mockResolvedValue([]);
    vi.spyOn(agendaApi, "listarCarteiras").mockResolvedValue([{ id_cedente: 1, nome_cedente: "Carteira Alfa" }]);
  });

  it("abre o detalhe e resolve uma pendência", async () => {
    const resolver = vi.spyOn(agendaApi, "resolverPendencia").mockResolvedValue(visita);
    const user = await abrirDetalhe();
    await user.click(screen.getByRole("button", { name: "Marcar como resolvida" }));
    await waitFor(() => expect(resolver).toHaveBeenCalledWith(5, 8));
  });

  it("pede confirmação antes de descartar o que foi digitado", async () => {
    const user = await abrirDetalhe();
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Editar" }));
    await user.type(screen.getByLabelText("Formato / Local"), "Online");
    await user.keyboard("{Escape}");

    expect(screen.getByRole("dialog", { name: "Descartar registro?" })).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.getByLabelText("Formato / Local")).toHaveValue("Online");
  });

  it("gera a ata e envia para os destinatários informados", async () => {
    vi.spyOn(agendaApi, "gerarAtaPdf").mockResolvedValue(new Blob(["%PDF-"]));
    const enviar = vi.spyOn(agendaApi, "enviarAta").mockResolvedValue({ destino: "destinatários selecionados" });
    renderTela(<AgendaPage />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole("button", { name: "Exportar visitas" }));
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: /Carteira Alfa/ }));
    await user.click(screen.getByRole("button", { name: "Pré-visualizar ATA" }));
    expect(screen.getByRole("heading", { name: "Ata de reunião" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Enviar" }));
    await user.click(screen.getByRole("button", { name: /Escolher destinatários/ }));
    await user.type(screen.getByLabelText("E-mails"), "ana@example.com");
    await user.click(screen.getByRole("button", { name: "Continuar" }));
    await user.click(screen.getByRole("button", { name: "Confirmar envio" }));

    expect(await screen.findByText(/ATA enviada para destinatários selecionados/)).toBeInTheDocument();
    const [visitaId, envio] = enviar.mock.calls[0];
    expect(visitaId).toBe(5);
    expect(envio.destinatarios).toEqual(["ana@example.com"]);
    expect(envio.html).toContain("Enviar a base");
  });
});
