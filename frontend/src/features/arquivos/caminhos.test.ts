import { describe, expect, it } from "vitest";

import { normalizarCaminho, obterCaminhoPai, possuiCaminhoMinimo } from "./caminhos";

describe("caminhos compartilhados", () => {
  it("aceita barras do Windows", () => {
    expect(normalizarCaminho(" \\\\servidor-demo\\pasta ")).toBe("//servidor-demo/pasta");
  });

  it("exige ao menos o servidor", () => {
    expect(possuiCaminhoMinimo("//servidor-demo")).toBe(true);
    expect(possuiCaminhoMinimo("//")).toBe(false);
    expect(possuiCaminhoMinimo("pasta/arquivo")).toBe(false);
  });

  it("sobe um nível até o servidor", () => {
    expect(obterCaminhoPai("//servidor-demo/a/b/")).toBe("//servidor-demo/a");
    expect(obterCaminhoPai("//servidor-demo")).toBe("");
  });
});
