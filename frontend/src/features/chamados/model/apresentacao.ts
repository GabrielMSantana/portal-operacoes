import { formatDate, formatDateTime, toTimestamp } from "@/lib/dates";
import type { Chamado } from "@/services/chamadosApi";

import { ETAPAS, PRIORIDADES, exibePrioridade, type RegistroAtendimento } from "./atendimento";
import { parseHistorico, parseInteracoes, type Solicitacao } from "./descricao";

export type GrupoComplementar = { label: string; items: string[] };
export type EventoAndamento = { titulo: string; descricao: string; data: string; indiceHistorico: number | null };

function formatarItem(item: string) {
  return item
    .replace(/^Tipo de area:/i, "Tipo de área:")
    .replace(/^Area:/i, "Área:")
    .replace(/^Possui usuarios:/i, "Possui usuários:")
    .replace(/^Usuario(\s+\d+:)/i, "Usuário$1")
    .replace(/^(Senha\s+\d+:).*$/i, "$1 ••••••")
    .replace(/\bNao\b/g, "Não");
}

const GRUPOS: Array<[string, RegExp]> = [
  ["Usuários", /^(usuario\s+\d+|possui usuarios):/i],
  ["Senhas", /^(senha\s+\d+|possui senha):/i],
  ["Links", /^(link\s+\d+|possui link):/i],
  ["Caminhos", /^(caminho\s+\d+|possui caminhos):/i],
];

export function agruparComplementares({ area, complementares }: Solicitacao): GrupoComplementar[] {
  return [
    { label: "Área", items: area },
    ...GRUPOS.map(([label, padrao]) => ({ label, items: complementares.filter((item) => padrao.test(item)) })),
  ]
    .filter((grupo) => grupo.items.length)
    .map((grupo) => ({ ...grupo, items: grupo.items.map(formatarItem) }));
}

export function descreverTipoSolicitacao({ tipoSolicitacao }: Solicitacao) {
  const tipo = tipoSolicitacao.replace(/^Tipo de solicitacao:\s*/i, "").trim();
  return tipo.toLowerCase() === "transferencia de arquivo" ? "Transferência de arquivo" : tipo;
}

function descreverRegistro(registro: RegistroAtendimento) {
  const mesmaPessoa = registro.responsavelNome.toLowerCase() === registro.autor.toLowerCase();
  const detalhes = [
    registro.responsavelNome && `Responsável: ${registro.responsavelNome}`,
    registro.plataforma && `Plataforma: ${registro.plataforma}`,
    !mesmaPessoa && `Atualizado por: ${registro.autor}`,
    registro.dataPrevista && `Finalização prevista: ${formatDate(registro.dataPrevista)}`,
    registro.passoAtual && `Passo atual: ${registro.passoAtual}`,
    registro.impedimento && `Impedimento: ${registro.impedimento}`,
  ];
  return [formatDateTime(registro.data), detalhes.filter(Boolean).join(" · ")].filter(Boolean).join("\n");
}

function tituloRegistro({ etapa, prioridade }: RegistroAtendimento) {
  const { label } = ETAPAS[etapa];
  return exibePrioridade(etapa) ? `${label} · ${PRIORIDADES[prioridade].label}` : label;
}

export function montarAndamento(chamado: Chamado): EventoAndamento[] {
  const eventos: EventoAndamento[] = [
    {
      titulo: "Chamado registrado",
      descricao: formatDateTime(chamado.criado_em),
      data: chamado.criado_em,
      indiceHistorico: null,
    },
    ...parseHistorico(chamado.descricao).map((registro, index) => ({
      titulo: tituloRegistro(registro),
      descricao: descreverRegistro(registro),
      data: registro.data,
      indiceHistorico: index,
    })),
    ...parseInteracoes(chamado.descricao).map((interacao) => ({
      titulo: "Resposta do solicitante",
      descricao: [formatDateTime(interacao.data), `Autor: ${interacao.autor}`, interacao.mensagem].join("\n"),
      data: interacao.data,
      indiceHistorico: null,
    })),
  ];
  return eventos.sort((first, second) => toTimestamp(first.data) - toTimestamp(second.data));
}
