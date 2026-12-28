import { toTimestamp } from "@/lib/dates";
import type { AgendaPendenciaAberta } from "@/services/agendaApi";
import type { Chamado, ListaChamados } from "@/services/chamadosApi";

export type ShellAlertData = {
  id: string;
  title: string;
  message: string;
  route: string;
  chamadoId?: number;
};

const chaves = {
  chamadosGestao: (login: string) => `portal.chamados.alerta.gestao.${login}`,
  chamadosSolicitante: (login: string) => `portal.chamados.alerta.solicitante.${login}`,
  agenda: (login: string) => `portal.agenda.pendencias.${login}`,
};

function findNewest(chamados: Chamado[], getTimestamp: (item: Chamado) => number) {
  let newest: { item: Chamado; timestamp: number } | null = null;
  for (const item of chamados) {
    const timestamp = getTimestamp(item);
    if (timestamp > (newest?.timestamp ?? 0)) newest = { item, timestamp };
  }
  return newest;
}

/** Quem atende é avisado, uma vez por sessão, do chamado aberto mais recente. */
function alertaGestao(login: string, chamados: Chamado[]): ShellAlertData | null {
  const key = chaves.chamadosGestao(login);
  const newest = findNewest(chamados, (item) => (item.status === "open" ? toTimestamp(item.criado_em) : 0));
  if (!newest) {
    sessionStorage.removeItem(key);
    return null;
  }
  if (newest.timestamp <= Number(sessionStorage.getItem(key) ?? 0)) return null;

  sessionStorage.setItem(key, String(newest.timestamp));
  return {
    id: `gestao-${newest.item.id}-${newest.timestamp}`,
    route: "/chamados",
    chamadoId: newest.item.id,
    title: "Novo chamado recebido",
    message: `O chamado "${newest.item.titulo}" segue aberto e aguardando atendimento.`,
  };
}

/** O solicitante é avisado de atualizações; a primeira leitura só registra o ponto de partida. */
function alertaSolicitante(login: string, chamados: Chamado[]): ShellAlertData | null {
  const key = chaves.chamadosSolicitante(login);
  const newest = findNewest(chamados, (item) => {
    const updatedAt = toTimestamp(item.atualizado_em);
    return updatedAt > toTimestamp(item.criado_em) ? updatedAt : 0;
  });
  if (!newest) return null;

  const seen = Number(localStorage.getItem(key) ?? 0);
  if (newest.timestamp <= seen) return null;

  localStorage.setItem(key, String(newest.timestamp));
  if (!seen) return null;
  return {
    id: `solicitante-${newest.item.id}-${newest.timestamp}`,
    route: "/chamados",
    chamadoId: newest.item.id,
    title: "Chamado atualizado",
    message: `O chamado "${newest.item.titulo}" recebeu uma nova atualização.`,
  };
}

/** Quem acabou de alterar o próprio chamado não precisa ser avisado dessa alteração. */
export function marcarChamadoComoVisto(login: string, chamado: Chamado) {
  const key = chaves.chamadosSolicitante(login);
  const timestamp = toTimestamp(chamado.atualizado_em);
  if (timestamp > Number(localStorage.getItem(key) ?? 0)) localStorage.setItem(key, String(timestamp));
}

export function resolveChamadoAlert(login: string, { itens, modo_gestao }: ListaChamados) {
  return modo_gestao ? alertaGestao(login, itens) : alertaSolicitante(login, itens);
}

export function resolveAgendaAlert(login: string, pendencias: AgendaPendenciaAberta[]): ShellAlertData | null {
  if (!pendencias.length) return null;

  const key = chaves.agenda(login);
  const signature = pendencias
    .map((item) => item.id)
    .sort((a, b) => a - b)
    .join("-");
  if (signature === sessionStorage.getItem(key)) return null;

  sessionStorage.setItem(key, signature);
  return {
    id: `agenda-pendencias-${signature}`,
    route: "/agenda",
    title: "Pendências abertas na Agenda",
    message:
      pendencias.length === 1
        ? `Você possui 1 pendência aberta na agenda da carteira ${pendencias[0].carteira}.`
        : `Você possui ${pendencias.length} pendências abertas na Agenda.`,
  };
}

export function clearSessionAlerts(login: string) {
  sessionStorage.removeItem(chaves.chamadosGestao(login));
  sessionStorage.removeItem(chaves.agenda(login));
}
