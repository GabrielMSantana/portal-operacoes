import type { Chamado, ChamadoPrioridade, ChamadoStatus } from "@/services/chamadosApi";

/** Etapas do atendimento. A API só conhece aberto, em andamento e fechado. */
export type EtapaAtendimento =
  | "aberto"
  | "em_avaliacao_time"
  | "definicao_prazo"
  | "aguardando_informacoes"
  | "em_andamento"
  | "fase_testes"
  | "pausado"
  | "fechado";

export type Tom = "success" | "warning" | "accent" | "danger";

type EtapaConfig = { label: string; tom: Tom; status: ChamadoStatus };

export const ETAPAS: Record<EtapaAtendimento, EtapaConfig> = {
  aberto: { label: "Aberto", tom: "warning", status: "open" },
  em_andamento: { label: "Em andamento", tom: "accent", status: "in_progress" },
  fase_testes: { label: "Fase de testes", tom: "accent", status: "in_progress" },
  fechado: { label: "Fechado", tom: "success", status: "closed" },
  pausado: { label: "Pausado", tom: "danger", status: "in_progress" },
  em_avaliacao_time: { label: "Em avaliação do time", tom: "accent", status: "open" },
  definicao_prazo: { label: "Definição de prazo", tom: "warning", status: "open" },
  aguardando_informacoes: { label: "Aguardando informações", tom: "warning", status: "open" },
};

export const PRIORIDADES: Record<ChamadoPrioridade, { label: string; tom: Tom }> = {
  low: { label: "Baixa", tom: "success" },
  medium: { label: "Média", tom: "accent" },
  high: { label: "Alta", tom: "warning" },
  urgent: { label: "Urgente", tom: "danger" },
};

const ETAPA_POR_STATUS: Record<ChamadoStatus, EtapaAtendimento> = {
  open: "aberto",
  in_progress: "em_andamento",
  closed: "fechado",
};

export type AtendimentoForm = {
  etapa: EtapaAtendimento;
  prioridade: ChamadoPrioridade;
  responsavelLogin: string;
  responsavelNome: string;
  plataforma: string;
  dataPrevista: string;
  passoAtual: string;
  impedimento: string;
};

export type RegistroAtendimento = AtendimentoForm & { data: string; autor: string };

export function normalizarEtapa(value: string): EtapaAtendimento | null {
  const etapa = value.trim().toLowerCase();
  return Object.hasOwn(ETAPAS, etapa) ? (etapa as EtapaAtendimento) : null;
}

export function normalizarPrioridade(value: string): ChamadoPrioridade {
  const prioridade = value.trim().toLowerCase();
  return Object.hasOwn(PRIORIDADES, prioridade) ? (prioridade as ChamadoPrioridade) : "medium";
}

export function etapaDoStatus(status: Chamado["status"]) {
  return ETAPA_POR_STATUS[status];
}

export const exigeImpedimento = (etapa: EtapaAtendimento) => etapa === "pausado" || etapa === "aguardando_informacoes";
export const exigeDataPrevista = (etapa: EtapaAtendimento) => etapa === "definicao_prazo";
export const exibePrioridade = (etapa: EtapaAtendimento) => etapa !== "em_avaliacao_time";

export function validarAtendimento(form: AtendimentoForm, plataformaCadastrada: boolean) {
  if (exigeImpedimento(form.etapa) && !form.impedimento.trim()) {
    return "Informe o impedimento para continuar com esse status.";
  }
  if (exigeDataPrevista(form.etapa) && !form.dataPrevista) {
    return "Informe a data prevista de finalização para continuar com esse status.";
  }
  if (form.plataforma.trim() && !plataformaCadastrada) {
    return "Selecione uma plataforma existente ou crie a nova antes de salvar.";
  }
  return "";
}
