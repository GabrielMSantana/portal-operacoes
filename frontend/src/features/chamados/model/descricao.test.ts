import { describe, expect, it } from "vitest";

import { criarChamado } from "@/test/fixtures";

import { agruparComplementares, montarAndamento } from "./apresentacao";
import type { AtendimentoForm } from "./atendimento";
import {
  adicionarInteracao,
  atualizarResumo,
  etapaDoChamado,
  parseControle,
  parseHistorico,
  parseInteracoes,
  parseSolicitacao,
  registrarAtendimento,
  statusParaFiltro,
} from "./descricao";

const form: AtendimentoForm = {
  etapa: "aguardando_informacoes",
  prioridade: "high",
  responsavelLogin: "dev.teste",
  responsavelNome: "Dev de Teste",
  plataforma: "Portal",
  dataPrevista: "",
  passoAtual: "Lendo || o log",
  impedimento: "Falta o arquivo",
};
const original = criarChamado().descricao;

describe("descrição do chamado", () => {
  it("separa o texto do solicitante dos dados complementares", () => {
    const solicitacao = parseSolicitacao(`${original}\n\nPossui link: Sim\nLink 1: https://example.com`);
    expect(solicitacao.textoPrincipal).toBe("O relatório não abre.");
    expect(solicitacao.area).toEqual(["Tipo de area: Interna", "Area: Operações"]);
    expect(solicitacao.complementares).toHaveLength(2);
  });

  it("mascara senhas gravadas em chamados antigos", () => {
    const solicitacao = parseSolicitacao(`${original}\n\nPossui senha: Sim\nSenha 1: valor-antigo`);
    expect(JSON.stringify(agruparComplementares(solicitacao))).not.toContain("valor-antigo");
  });

  it("grava e relê o atendimento, inclusive com o separador no texto", () => {
    const { descricao } = registrarAtendimento(original, form, "Dev de Teste", null);
    expect(parseControle(descricao)).toMatchObject({ etapa: form.etapa, impedimento: form.impedimento });
    expect(parseHistorico(descricao)).toMatchObject([{ ...form, autor: "Dev de Teste" }]);
    expect(parseSolicitacao(descricao).textoPrincipal).toBe("O relatório não abre.");
  });

  it("não perde a resposta do solicitante quando o time atualiza o chamado", () => {
    const pausado = registrarAtendimento(original, form, "Dev", null).descricao;
    const respondido = adicionarInteracao(pausado, "Segue o arquivo", "Ana");
    const { descricao } = registrarAtendimento(respondido, { ...form, etapa: "em_andamento" }, "Dev", null);

    expect(parseInteracoes(descricao)).toMatchObject([{ autor: "Ana", mensagem: "Segue o arquivo" }]);
    expect(parseHistorico(descricao)).toHaveLength(2);
    expect(montarAndamento(criarChamado({ descricao }))).toHaveLength(4);
  });

  it("corrigir um andamento antigo não muda a situação atual", () => {
    const primeiro = registrarAtendimento(original, form, "Dev", null).descricao;
    const segundo = registrarAtendimento(primeiro, { ...form, etapa: "fechado" }, "Dev", null).descricao;
    const corrigido = registrarAtendimento(segundo, { ...form, passoAtual: "Corrigido" }, "Outro", 0);

    expect(corrigido.etapa).toBe("fechado");
    expect(parseControle(corrigido.descricao).etapa).toBe("fechado");
    expect(parseHistorico(corrigido.descricao)[0]).toMatchObject({ passoAtual: "Corrigido", autor: "Dev" });
  });

  it("troca só o resumo e preserva área, tipo e atendimento", () => {
    const { descricao } = registrarAtendimento(original, form, "Dev", null);
    const editada = atualizarResumo(descricao, "Novo texto");
    expect(parseSolicitacao(editada)).toMatchObject({
      textoPrincipal: "Novo texto",
      tipoSolicitacao: "Tipo de solicitacao: Outro",
    });
    expect(parseHistorico(editada)).toHaveLength(1);
  });

  it("conta etapas intermediárias como em andamento", () => {
    const { descricao } = registrarAtendimento(original, form, "Dev", null);
    const chamado = criarChamado({ descricao, status: "open" });
    expect(etapaDoChamado(chamado)).toBe("aguardando_informacoes");
    expect(statusParaFiltro(chamado)).toBe("in_progress");
  });
});
