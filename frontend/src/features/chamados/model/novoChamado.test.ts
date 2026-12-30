import { describe, expect, it } from "vitest";

import { FORM_INICIAL, classificarTipo, montarDescricao, validarNovoChamado, type NovoChamadoForm } from "./novoChamado";

const carga: NovoChamadoForm = {
  ...FORM_INICIAL,
  areaTipo: "interna",
  areaId: "1",
  areaNome: "Operações",
  tipoId: "2",
  tipoNome: "Carga",
  tipo: "carga",
  titulo: "Carga diária",
  descricao: "Executar a carga",
  possuiUsuarios: false,
  possuiSenha: true,
  possuiLinks: false,
  caminhos: ["//servidor-demo/entrada", " "],
};

describe("novo chamado", () => {
  it("classifica o tipo pelo nome, com ou sem acento", () => {
    expect(classificarTipo("Transferência de Arquivo")).toBe("transferencia_arquivo");
    expect(classificarTipo("Carga")).toBe("carga");
    expect(classificarTipo("Dúvida")).toBe("outro");
  });

  it("cobra os complementos só em transferência e carga", () => {
    expect(validarNovoChamado(carga)).toBe("");
    expect(validarNovoChamado({ ...carga, caminhos: [""] })).toBe("Preencha ao menos um caminho.");
    expect(validarNovoChamado({ ...carga, possuiSenha: null })).toBe("Informe se a solicitação possui senhas.");
    expect(validarNovoChamado({ ...carga, tipo: "outro", caminhos: [""], possuiSenha: null })).toBe("");
  });

  it("monta a descrição só com os itens preenchidos", () => {
    const descricao = montarDescricao(carga);
    expect(descricao).toContain("Area: Operações");
    expect(descricao).toContain("Caminho 1: //servidor-demo/entrada");
    expect(descricao).not.toContain("Caminho 2");
    expect(descricao).not.toContain("Usuario 1");
  });
});
