import { eachDayOfInterval, endOfMonth, endOfWeek, format, startOfMonth, startOfWeek } from "date-fns";
import { ptBR } from "date-fns/locale";

export const DIAS_SEMANA = ["D", "S", "T", "Q", "Q", "S", "S"];

export const MESES = Array.from({ length: 12 }, (_, index) => ({
  value: String(index + 1).padStart(2, "0"),
  label: format(new Date(2026, index, 1), "MMM", { locale: ptBR }).replace(".", ""),
}));

/** Semanas completas que cobrem o mês, de domingo a sábado. */
export function diasDoMes(mes: Date) {
  return eachDayOfInterval({ start: startOfWeek(startOfMonth(mes)), end: endOfWeek(endOfMonth(mes)) });
}

export const nomeDoMes = (data: Date) => format(data, "MMMM 'de' yyyy", { locale: ptBR });
export const dataPorExtenso = (data: Date) => format(data, "EEEE, dd 'de' MMMM 'de' yyyy", { locale: ptBR });
