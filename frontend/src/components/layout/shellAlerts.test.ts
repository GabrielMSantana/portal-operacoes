import { describe, expect, it } from "vitest";

import { criarChamado } from "@/test/fixtures";

import { marcarChamadoComoVisto, resolveChamadoAlert } from "./shellAlerts";

const resumo = { total: 0, abertos: 0, em_andamento: 0, fechados: 0 };

describe("resolveChamadoAlert", () => {
  it("avisa quem atende uma única vez sobre o chamado aberto mais recente", () => {
    const lista = {
      resumo,
      modo_gestao: true,
      itens: [
        criarChamado({ id: 1, criado_em: "2026-05-01 08:00:00" }),
        criarChamado({ id: 2, criado_em: "2026-05-02 08:00:00" }),
        criarChamado({ id: 3, criado_em: "2026-05-03 08:00:00", status: "closed" }),
      ],
    };
    expect(resolveChamadoAlert("dev", lista)?.chamadoId).toBe(2);
    expect(resolveChamadoAlert("dev", lista)).toBeNull();
  });

  it("avisa o solicitante só das atualizações posteriores à primeira leitura", () => {
    const lista = (atualizado_em: string) => ({
      resumo,
      modo_gestao: false,
      itens: [criarChamado({ id: 7, atualizado_em })],
    });
    expect(resolveChamadoAlert("ana", lista("2026-05-05 10:00:00"))).toBeNull();
    expect(resolveChamadoAlert("ana", lista("2026-05-06 10:00:00"))?.chamadoId).toBe(7);
  });

  it("não avisa o solicitante da alteração que ele mesmo fez", () => {
    const lista = (atualizado_em: string) => ({
      resumo,
      modo_gestao: false,
      itens: [criarChamado({ id: 7, atualizado_em })],
    });
    resolveChamadoAlert("ana", lista("2026-05-05 10:00:00"));
    marcarChamadoComoVisto("ana", criarChamado({ id: 7, atualizado_em: "2026-05-06 10:00:00" }));
    expect(resolveChamadoAlert("ana", lista("2026-05-06 10:00:00"))).toBeNull();
    expect(resolveChamadoAlert("ana", lista("2026-05-07 10:00:00"))?.chamadoId).toBe(7);
  });
});
