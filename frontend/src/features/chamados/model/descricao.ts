import type { Chamado } from "@/services/chamadosApi";

import {
  etapaDoStatus,
  exibePrioridade,
  normalizarEtapa,
  normalizarPrioridade,
  ETAPAS,
  type AtendimentoForm,
  type EtapaAtendimento,
  type RegistroAtendimento,
} from "./atendimento";

/**
 * A API guarda tudo no campo `descricao`: o texto do solicitante e, depois dele,
 * blocos marcados com o controle, o histórico e as respostas. Este módulo é o
 * único que conhece esse formato, que o backend também valida.
 */
const CONTROLE = "\n\n[CONTROLE_ATENDIMENTO]\n";
const HISTORICO = "\n\n[HISTORICO_ATENDIMENTO]\n";
const INTERACOES = "\n\n[INTERACOES_SOLICITANTE]\n";
const MARCADORES = [CONTROLE, HISTORICO, INTERACOES];
const SEPARADOR = "||";
const VALORES_VAZIOS = ["Nao informado", "Não informado", "Sem impedimento registrado"];

export type InteracaoSolicitante = { data: string; autor: string; mensagem: string };

export type Solicitacao = {
  area: string[];
  tipoSolicitacao: string;
  textoPrincipal: string;
  complementares: string[];
};

function primeiroMarcador(descricao: string, apartirDe = 0) {
  const posicoes = MARCADORES.map((marcador) => descricao.indexOf(marcador, apartirDe)).filter((index) => index >= 0);
  return posicoes.length ? Math.min(...posicoes) : descricao.length;
}

function extrairBloco(descricao: string, marcador: string) {
  const index = descricao.indexOf(marcador);
  if (index < 0) return "";
  const inicio = index + marcador.length;
  return descricao.slice(inicio, primeiroMarcador(descricao, inicio));
}

function linhasDe(texto: string) {
  return texto
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

function codificar(value: string) {
  return encodeURIComponent(value.replace(/\s+/g, " ").trim());
}

function decodificar(value = "") {
  try {
    return decodeURIComponent(value).trim();
  } catch {
    return value.trim();
  }
}

function limparOpcional(value = "") {
  const texto = value.trim();
  return VALORES_VAZIOS.includes(texto) ? "" : texto;
}

const ehLinhaArea = (linha: string) => /^(tipo de area|area):/i.test(linha);
const ehLinhaComplementar = (linha: string) => /^(possui |(usuario|senha|link|caminho)\s+\d+:)/i.test(linha);
const ehTipoSolicitacao = (secao: string) => /^tipo de solicitacao:/i.test(secao);

export function parseSolicitacao(descricao: string): Solicitacao {
  const secoes = descricao
    .slice(0, primeiroMarcador(descricao))
    .split(/\n\s*\n/)
    .map((item) => item.trim())
    .filter(Boolean);
  const linhas = secoes.flatMap(linhasDe);
  const tipoSolicitacao = secoes.find(ehTipoSolicitacao) ?? "";

  return {
    area: linhas.filter(ehLinhaArea),
    tipoSolicitacao,
    complementares: linhas.filter(ehLinhaComplementar),
    textoPrincipal: secoes
      .filter((secao) => {
        const conteudo = linhasDe(secao);
        return secao !== tipoSolicitacao && !conteudo.every(ehLinhaArea) && !conteudo.every(ehLinhaComplementar);
      })
      .join("\n\n"),
  };
}

export function parseControle(descricao: string) {
  const bloco = extrairBloco(descricao, CONTROLE);
  const campo = (rotulo: string) => bloco.match(new RegExp(`^${rotulo}:[ \\t]*(.+)$`, "m"))?.[1].trim() ?? "";

  return {
    etapa: normalizarEtapa(campo("Status atendimento")),
    responsavelLogin: campo("Responsavel login"),
    responsavelNome: campo("Responsavel nome"),
    plataforma: campo("Plataforma"),
    dataPrevista: campo("Data prevista"),
    passoAtual: limparOpcional(bloco.match(/Passo atual:\s*([\s\S]*?)(?:\nImpedimento:|$)/)?.[1]),
    impedimento: limparOpcional(bloco.match(/Impedimento:\s*([\s\S]*?)$/)?.[1]),
  };
}

export function parseHistorico(descricao: string): RegistroAtendimento[] {
  return linhasDe(extrairBloco(descricao, HISTORICO)).flatMap((linha) => {
    const [data, autor, etapaTexto = "", prioridade, login, nome, dataPrevista, passoAtual, impedimento, plataforma] =
      linha.split(SEPARADOR);
    const etapa = normalizarEtapa(etapaTexto);
    if (!data || !etapa || !prioridade) return [];
    return [
      {
        data,
        autor: decodificar(autor) || "Time de desenvolvimento",
        etapa,
        prioridade: normalizarPrioridade(prioridade),
        responsavelLogin: decodificar(login),
        responsavelNome: decodificar(nome),
        plataforma: decodificar(plataforma),
        dataPrevista: decodificar(dataPrevista),
        passoAtual: limparOpcional(decodificar(passoAtual)),
        impedimento: limparOpcional(decodificar(impedimento)),
      },
    ];
  });
}

export function parseInteracoes(descricao: string): InteracaoSolicitante[] {
  return linhasDe(extrairBloco(descricao, INTERACOES)).flatMap((linha) => {
    const [data, autor, mensagem] = linha.split(SEPARADOR);
    if (!data || !mensagem) return [];
    return [{ data, autor: decodificar(autor) || "Solicitante", mensagem: decodificar(mensagem) }];
  });
}

function serializarRegistro(registro: RegistroAtendimento) {
  return [
    registro.data,
    codificar(registro.autor),
    registro.etapa,
    registro.prioridade,
    ...[
      registro.responsavelLogin,
      registro.responsavelNome,
      registro.dataPrevista,
      registro.passoAtual,
      registro.impedimento,
      registro.plataforma,
    ].map(codificar),
  ].join(SEPARADOR);
}

function serializarControle(form: AtendimentoForm) {
  const campos: Array<[string, string]> = [
    ["Status atendimento", form.etapa],
    ["Responsavel login", form.responsavelLogin],
    ["Responsavel nome", form.responsavelNome],
    ["Plataforma", form.plataforma],
    ["Data prevista", form.dataPrevista],
    ["Passo atual", form.passoAtual],
    ["Impedimento", form.impedimento],
  ];
  return campos
    .filter(([, valor]) => valor.trim())
    .map(([rotulo, valor]) => `${rotulo}: ${valor.trim()}`)
    .join("\n");
}

/**
 * Grava um andamento novo, ou corrige o de `indiceEditado`, sem perder as respostas do solicitante.
 * O controle espelha sempre o último andamento: corrigir um registro antigo não muda a situação atual.
 */
export function registrarAtendimento(
  descricao: string,
  form: AtendimentoForm,
  autor: string,
  indiceEditado: number | null,
) {
  const historico = parseHistorico(descricao);
  const existente = indiceEditado === null ? undefined : historico[indiceEditado];
  const registro: RegistroAtendimento = {
    ...form,
    data: existente?.data ?? new Date().toISOString(),
    autor: existente?.autor ?? autor,
  };
  const proximo = existente
    ? historico.map((item, index) => (index === indiceEditado ? registro : item))
    : [...historico, registro];
  const vigente = proximo[proximo.length - 1];
  const interacoes = extrairBloco(descricao, INTERACOES);
  const atualizada = [
    descricao.slice(0, primeiroMarcador(descricao)).trim(),
    CONTROLE,
    serializarControle(vigente),
    HISTORICO,
    proximo.map(serializarRegistro).join("\n"),
    interacoes ? `${INTERACOES}${interacoes}` : "",
  ].join("");

  return { descricao: atualizada, etapa: vigente.etapa, prioridade: vigente.prioridade };
}

export function atualizarResumo(descricao: string, resumo: string) {
  const { area, tipoSolicitacao, complementares } = parseSolicitacao(descricao);
  const solicitacao = [area.join("\n"), tipoSolicitacao, resumo.trim(), complementares.join("\n")]
    .filter(Boolean)
    .join("\n\n");
  return `${solicitacao}${descricao.slice(primeiroMarcador(descricao))}`;
}

export function adicionarInteracao(descricao: string, mensagem: string, autor: string) {
  const linha = [new Date().toISOString(), codificar(autor), codificar(mensagem)].join(SEPARADOR);
  return `${descricao}${descricao.includes(INTERACOES) ? "\n" : INTERACOES}${linha}`;
}

export function etapaDoChamado(chamado: Chamado): EtapaAtendimento {
  return parseControle(chamado.descricao).etapa ?? etapaDoStatus(chamado.status);
}

/** Etapas intermediárias contam como "em andamento" nos filtros, mesmo quando a API as guarda como abertas. */
export function statusParaFiltro(chamado: Chamado): Chamado["status"] {
  const etapa = etapaDoChamado(chamado);
  if (etapa === "aberto" || etapa === "fechado") return ETAPAS[etapa].status;
  return "in_progress";
}

/** A prioridade só aparece depois da primeira triagem. */
export function temPrioridadeDefinida(chamado: Chamado) {
  return parseHistorico(chamado.descricao).length > 0 && exibePrioridade(etapaDoChamado(chamado));
}
