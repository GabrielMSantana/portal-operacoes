import { afterEach, describe, expect, it, vi } from "vitest";

import { buildCsv, csvEscape } from "./csv";
import { formatDate, formatDateTime, parseApiDate, toDateInput, toTimestamp } from "./dates";
import { formatBytes, formatCpf, formatPercent, getInitials, normalizeText } from "./format";

afterEach(() => vi.useRealTimers());

describe("datas", () => {
  it("lê data simples no fuso local, sem voltar um dia", () => {
    expect(parseApiDate("2026-05-09")?.getDate()).toBe(9);
    expect(formatDate("2026-05-09")).toBe("09/05/2026");
  });

  it("aceita o formato com espaço devolvido pela API", () => {
    expect(formatDateTime("2026-05-09 14:30:00")).toBe("09/05/2026 14:30");
  });

  it("não quebra com valor vazio ou inválido", () => {
    expect(formatDate(null)).toBe("-");
    expect(formatDate("sem data")).toBe("sem data");
    expect(toTimestamp("sem data")).toBe(0);
  });

  it("usa o dia local no campo de data, mesmo tarde da noite", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 4, 9, 23, 30));
    expect(toDateInput()).toBe("2026-05-09");
  });
});

describe("formatos", () => {
  it("formata CPF completo e preserva o que não reconhece", () => {
    expect(formatCpf("00000000191")).toBe("000.000.001-91");
    expect(formatCpf("123")).toBe("123");
    expect(formatCpf(null)).toBe("-");
  });

  it("escolhe a unidade do tamanho do arquivo", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
  });

  it("formata percentual, iniciais e texto para busca", () => {
    expect(formatPercent(98.456)).toBe("98,46%");
    expect(getInitials("pessoa de teste")).toBe("PD");
    expect(normalizeText("  Transferência ")).toBe("transferencia");
  });
});

describe("csv", () => {
  it("escapa aspas e separadores", () => {
    expect(buildCsv(["Nome", "Obs"], [['Ana "A"', "um;dois"]])).toBe('"Nome";"Obs"\n"Ana ""A""";"um;dois"');
  });

  it.each(["=1+1", "+cmd", "-cmd", "@SUM(A1)"])("neutraliza a fórmula %s", (value) => {
    expect(csvEscape(value)).toBe(`"'${value}"`);
  });

  it("mantém números negativos como números", () => {
    expect(csvEscape(-12.5)).toBe('"-12.5"');
  });
});
