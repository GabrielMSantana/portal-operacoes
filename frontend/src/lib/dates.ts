import { format } from "date-fns";

const DATA_SIMPLES = /^(\d{4})-(\d{2})-(\d{2})$/;

/** Data no fuso local; `toISOString` viraria o dia à noite no Brasil. */
export function toDateInput(date = new Date()) {
  return format(date, "yyyy-MM-dd");
}

/** Aceita "2026-05-09 14:30:00" e ISO; devolve null quando o valor não é uma data. */
export function parseApiDate(value?: string | null) {
  const text = String(value ?? "").trim();
  if (!text) return null;
  const date = new Date(DATA_SIMPLES.test(text) ? `${text}T00:00:00` : text.replace(" ", "T"));
  return Number.isNaN(date.getTime()) ? null : date;
}

export function toTimestamp(value?: string | null) {
  return parseApiDate(value)?.getTime() ?? 0;
}

function formatWith(pattern: string) {
  return (value?: string | null) => {
    const date = parseApiDate(value);
    return date ? format(date, pattern) : value || "-";
  };
}

export const formatDate = formatWith("dd/MM/yyyy");
export const formatDateTime = formatWith("dd/MM/yyyy HH:mm");
export const formatShortDateTime = formatWith("dd/MM HH:mm");
