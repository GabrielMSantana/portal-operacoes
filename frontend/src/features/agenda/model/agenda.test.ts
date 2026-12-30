import { describe, expect, it } from "vitest";

import { criarVisita } from "@/test/fixtures";

import { juntarAnexos } from "./anexos";
import { parseDestinatarios } from "./destinatarios";
import { resumirVisitas, validarPeriodo } from "./relatorio";
import { montarRelatorioHtml } from "./relatorioHtml";
import { faixaHorario, filtrarVisitas, ordenarVisitas, proximasDoMes, rotuloUsuario } from "./visita";
import { formAlterado, formDaVisita, formVazio, montarPayload, validarForm } from "./visitaForm";

const visitas = [
  criarVisita({ id: 1, date: "2026-05-20" }),
  criarVisita({
    id: 2,
    date: "2026-05-10",
    carteira: "Carteira Beta",
    status_visita: "REALIZADA",
    pendencias: [{ id: 1, descricao: "Enviar <b>base</b>", status_pendencia: "PENDENTE" }],
  }),
  criarVisita({
    id: 3,
    date: "2026-06-01",
    pendencias: [{ id: 2, descricao: "Feita", status_pendencia: "RESOLVIDA" }],
  }),
];
const ids = (lista: typeof visitas) => lista.map((visita) => visita.id);

describe("visitas", () => {
  it("ordena por data e horário", () => {
    expect(ids(ordenarVisitas(visitas))).toEqual([2, 1, 3]);
  });

  it("filtra por período, carteira, status e pendência aberta", () => {
    expect(ids(filtrarVisitas(visitas, {}))).toEqual([1, 2, 3]);
    expect(ids(filtrarVisitas(visitas, { inicio: "2026-05-15", fim: "2026-05-31" }))).toEqual([1]);
    expect(ids(filtrarVisitas(visitas, { carteira: " carteira beta " }))).toEqual([2]);
    expect(ids(filtrarVisitas(visitas, { status: "AGENDADA" }))).toEqual([1, 3]);
    expect(ids(filtrarVisitas(visitas, { pendencias: "COM" }))).toEqual([2]);
    expect(ids(filtrarVisitas(visitas, { pendencias: "SEM" }))).toEqual([1, 3]);
  });

  it("lista como próximas só as agendadas até o fim do mês", () => {
    expect(ids(proximasDoMes(visitas, "2026-05-09"))).toEqual([1]);
  });

  it("formata horário e autor", () => {
    expect(faixaHorario(visitas[0])).toBe("09:00 - 10:30");
    expect(rotuloUsuario("PESSOA DE TESTE", "x")).toBe("Pessoa De");
    expect(rotuloUsuario(null, "pessoa.teste")).toBe("PESSOA.TESTE");
  });
});

describe("formulário de visita", () => {
  const valido = { ...formVazio("2026-05-10"), carteira: "Carteira Alfa", motivoVisita: "Alinhamento" };

  it("aponta o erro e a aba em que ele está", () => {
    expect(validarForm(valido)).toBeNull();
    expect(validarForm({ ...valido, motivoVisita: "<br>" })?.aba).toBe("agendamento");
    expect(validarForm({ ...valido, horarioSaida: "07:00" })?.mensagem).toMatch(/depois da entrada/);
    expect(validarForm({ ...valido, horarioEntrada: "25:00" })?.mensagem).toMatch(/HH:MM/);
    expect(validarForm({ ...valido, pendencias: [{ descricao: "", responsavel: "TI" }] })?.aba).toBe("pendencias");
  });

  it("descarta linhas vazias e limpa o HTML antes de enviar", () => {
    const payload = montarPayload({
      ...valido,
      motivoVisita: '<p>Oi<img src=x onerror="x()"></p>',
      pendencias: [{ descricao: " " }, { descricao: " Ajustar " }],
      participantes: [{ tipo: "INTERNO", nome: "" }],
    });
    expect(payload.motivo_visita).toBe("<p>Oi</p>");
    expect(payload.pendencias).toMatchObject([{ descricao: "Ajustar", status_pendencia: "PENDENTE" }]);
    expect(payload.participantes).toEqual([]);
  });

  it("só considera alterado o que muda o registro", () => {
    const inicial = formDaVisita(visitas[1]);
    expect(formAlterado(inicial, { ...inicial, participantes: [{ tipo: "EXTERNO", nome: "" }] })).toBe(false);
    expect(formAlterado(inicial, { ...inicial, localVisita: "Online" })).toBe(true);
  });
});

describe("exportação", () => {
  it("resume as visitas do relatório", () => {
    expect(resumirVisitas(visitas)).toMatchObject({
      total: 3,
      carteiras: 2,
      realizadas: 1,
      taxaRealizacao: 33,
      comPendencia: 1,
      pendencias: 2,
    });
  });

  it("escapa os dados no HTML do relatório", () => {
    const html = montarRelatorioHtml(visitas, { inicio: "2026-05-01", fim: "2026-05-31", carteira: "", status: "" });
    expect(html).toContain("Enviar &lt;b&gt;base&lt;/b&gt;");
    expect(html).toContain("01/05/2026 a 31/05/2026");
    expect(html).toContain("<p>Alinhamento mensal</p>");
  });

  it("valida o período", () => {
    expect(validarPeriodo({ inicio: "", fim: "2026-05-31" })).toMatch(/Informe/);
    expect(validarPeriodo({ inicio: "2026-06-01", fim: "2026-05-31" })).toMatch(/menor ou igual/);
    expect(validarPeriodo({ inicio: "2026-05-01", fim: "2026-05-31" })).toBe("");
  });

  it("reconhece destinatários com qualquer separador, sem repetir", () => {
    expect(parseDestinatarios("a@example.com; B@example.com,\na@example.com").emails).toEqual([
      "a@example.com",
      "b@example.com",
    ]);
    expect(parseDestinatarios("invalido").error).toMatch(/inválido/);
    expect(parseDestinatarios(Array.from({ length: 21 }, (_, i) => `p${i}@example.com`).join(" ")).error).toMatch(/20/);
  });

  it("limita quantidade e tamanho dos anexos", () => {
    const arquivo = (tamanho = 1) => Object.defineProperty(new File([], "a.txt"), "size", { value: tamanho });
    expect(juntarAnexos([], [arquivo(), arquivo(11 * 1024 * 1024)])).toMatchObject({ aviso: expect.stringMatching(/10 MB/) });
    expect(juntarAnexos([], Array.from({ length: 6 }, () => arquivo())).anexos).toHaveLength(5);
  });
});
