export function formatCpf(value?: string | null) {
  const digits = (value ?? "").replace(/\D/g, "");
  if (digits.length !== 11) return value || "-";
  return digits.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, "$1.$2.$3-$4");
}

export function formatNumber(value: unknown, maximumFractionDigits = 0) {
  return new Intl.NumberFormat("pt-BR", { maximumFractionDigits }).format(Number(value || 0));
}

export function formatPercent(value: unknown) {
  return `${new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(value || 0))}%`;
}

const UNIDADES = ["B", "KB", "MB", "GB"];

export function formatBytes(value: number) {
  let restante = value;
  let unidade = 0;
  while (restante >= 1024 && unidade < UNIDADES.length - 1) {
    restante /= 1024;
    unidade += 1;
  }
  return unidade === 0 ? `${restante} B` : `${restante.toFixed(1)} ${UNIDADES[unidade]}`;
}

export function getInitials(name?: string | null) {
  const parts = (name ?? "").trim().split(/\s+/).filter(Boolean).slice(0, 2);
  return parts.map((part) => part[0].toUpperCase()).join("") || "US";
}

/** Minúsculas e sem acentos, para buscas e comparações. */
export function normalizeText(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}
