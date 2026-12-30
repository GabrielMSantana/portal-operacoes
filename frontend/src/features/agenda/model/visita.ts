import type { AgendaPendenciaAberta, Participante, Pendencia, StatusVisita, Visita } from "@/services/agendaApi";

export const STATUS_VISITA: StatusVisita[] = ["AGENDADA", "REALIZADA", "CANCELADA", "REAGENDADA"];

export type OpcaoSelect = { value: string; label: string };

export const OPCOES_STATUS: OpcaoSelect[] = STATUS_VISITA.map((status) => ({ value: status, label: status }));
export const OPCOES_STATUS_FILTRO: OpcaoSelect[] = [{ value: "", label: "Todos os status" }, ...OPCOES_STATUS];
export const OPCOES_PENDENCIAS_FILTRO: OpcaoSelect[] = [
  { value: "", label: "Todas" },
  { value: "COM", label: "Com pendência" },
  { value: "SEM", label: "Sem pendência" },
];

export type FiltrosVisita = {
  inicio: string;
  fim: string;
  carteira: string;
  status: string;
  pendencias: string;
};

export const FILTROS_VAZIOS: FiltrosVisita = { inicio: "", fim: "", carteira: "", status: "", pendencias: "" };

export const horaCurta = (value?: string | null) => (value ?? "").slice(0, 5);

export function faixaHorario({ horario_entrada, horario_saida }: Pick<Visita, "horario_entrada" | "horario_saida">) {
  return [horaCurta(horario_entrada), horaCurta(horario_saida)].filter(Boolean).join(" - ");
}

function nomeCurto(value?: string | null) {
  return (value ?? "")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((nome) => `${nome.charAt(0).toUpperCase()}${nome.slice(1).toLowerCase()}`)
    .join(" ");
}

/** Nome da pessoa ou, na falta dele, o login. */
export function rotuloUsuario(nome?: string | null, login?: string | null) {
  return nomeCurto(nome) || (login ?? "").trim().toUpperCase();
}

export function isPendenciaAberta(item: Pendencia | AgendaPendenciaAberta) {
  return (item.status_pendencia ?? "PENDENTE").toUpperCase() !== "RESOLVIDA";
}

export const pendenciasAbertas = (visita: Visita) => visita.pendencias.filter(isPendenciaAberta);
export const temPendenciaAberta = (visita: Visita) => visita.pendencias.some(isPendenciaAberta);

export function participantesDe(visita: Visita, tipo: Participante["tipo"]) {
  return visita.participantes.filter((item) => item.tipo === tipo);
}

export function ordenarVisitas(visitas: Visita[]) {
  return [...visitas].sort(
    (a, b) => a.date.localeCompare(b.date) || a.horario_entrada.localeCompare(b.horario_entrada),
  );
}

const mesmaCarteira = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase();

export function filtrarVisitas(visitas: Visita[], filtros: Partial<FiltrosVisita>) {
  const { inicio, fim, carteira = "", status, pendencias } = filtros;
  return visitas.filter(
    (visita) =>
      (!inicio || visita.date >= inicio) &&
      (!fim || visita.date <= fim) &&
      (!carteira.trim() || mesmaCarteira(visita.carteira, carteira)) &&
      (!status || visita.status_visita === status) &&
      (!pendencias || temPendenciaAberta(visita) === (pendencias === "COM")),
  );
}

export function agruparPorDia(visitas: Visita[]) {
  const grupos = new Map<string, Visita[]>();
  visitas.forEach((visita) => grupos.set(visita.date, [...(grupos.get(visita.date) ?? []), visita]));
  return grupos;
}

/** Visitas ainda agendadas, de hoje até o fim do mês corrente. */
export function proximasDoMes(visitas: Visita[], hoje: string) {
  return visitas.filter(
    (visita) => visita.date >= hoje && visita.date.startsWith(hoje.slice(0, 7)) && visita.status_visita === "AGENDADA",
  );
}

export function contarCarteiras(visitas: Visita[]) {
  return new Set(visitas.map((visita) => visita.carteira.trim()).filter(Boolean)).size;
}
