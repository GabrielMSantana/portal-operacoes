import { downloadBlob } from "./download";

/** Prefixa células que uma planilha interpretaria como fórmula. */
function neutralizarFormula(texto: string) {
  return /^[=+\-@\t\r]/.test(texto) && !/^[+-]?\d+([.,]\d+)*$/.test(texto) ? `'${texto}` : texto;
}

export function csvEscape(value: unknown) {
  const text = neutralizarFormula(String(value ?? ""));
  return `"${text.replace(/"/g, '""')}"`;
}

export function buildCsv(header: string[], rows: unknown[][]) {
  return [header, ...rows].map((row) => row.map(csvEscape).join(";")).join("\n");
}

/** O BOM faz o Excel abrir o arquivo em UTF-8. */
export function downloadCsv(fileName: string, header: string[], rows: unknown[][]) {
  downloadBlob(new Blob(["\uFEFF", buildCsv(header, rows)], { type: "text/csv;charset=utf-8;" }), fileName);
}
