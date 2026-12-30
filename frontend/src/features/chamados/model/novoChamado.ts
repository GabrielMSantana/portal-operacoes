import { normalizeText } from "@/lib/format";
import type { NovoChamado } from "@/services/chamadosApi";

export type TipoSolicitacao = NovoChamado["tipo_solicitacao"];
export type AreaTipo = "" | "interna" | "externa";
export type Escolha = boolean | null;
export type CampoLista = "usuarios" | "links" | "caminhos";

export type NovoChamadoForm = {
  areaTipo: AreaTipo;
  areaId: string;
  areaNome: string;
  tipoId: string;
  tipoNome: string;
  tipo: TipoSolicitacao;
  titulo: string;
  descricao: string;
  possuiSenha: Escolha;
  possuiUsuarios: Escolha;
  usuarios: string[];
  possuiLinks: Escolha;
  links: string[];
  caminhos: string[];
  evidencia: File[];
};

export const FORM_INICIAL: NovoChamadoForm = {
  areaTipo: "",
  areaId: "",
  areaNome: "",
  tipoId: "",
  tipoNome: "",
  tipo: "outro",
  titulo: "",
  descricao: "",
  possuiSenha: null,
  possuiUsuarios: null,
  usuarios: [""],
  possuiLinks: null,
  links: [""],
  caminhos: [""],
  evidencia: [],
};

export const MAX_EVIDENCIAS = 5;
export const EXTENSOES_EVIDENCIA =
  ".png,.jpg,.jpeg,.gif,.webp,.pdf,.txt,.log,.csv,.xls,.xlsx,.doc,.docx,.ppt,.pptx,.msg,.eml,.zip,.json,.xml";

export const EXEMPLOS: Record<TipoSolicitacao, { titulo: string; descricao: string; caminhos: string }> = {
  transferencia_arquivo: {
    titulo: "Ex.: Transferir o arquivo retorno_clientes.csv para a pasta da operação",
    descricao:
      "Informe origem, destino, nome do arquivo, horário esperado e o impacto caso a transferência não aconteça.",
    caminhos: "Informe os caminhos de origem e destino usados no processo.",
  },
  carga: {
    titulo: "Ex.: Executar carga de contratos da carteira Alfa",
    descricao:
      "Descreva a carga, qual ambiente deve receber, a referência de data e o resultado esperado após a execução.",
    caminhos: "Informe os caminhos, pastas ou localizações usadas na carga.",
  },
  outro: {
    titulo: "Ex.: Ajuste na visão de acompanhamento do chamado",
    descricao: "Descreva o problema, em que tela acontece, qual impacto gera e qual resultado você espera.",
    caminhos: "",
  },
};

/** Transferência e carga pedem os dados de acesso e os caminhos do processo. */
export const pedeComplemento = (tipo: TipoSolicitacao) => tipo !== "outro";

export function classificarTipo(nome: string): TipoSolicitacao {
  const normalized = normalizeText(nome);
  if (normalized.includes("transferencia") && normalized.includes("arquivo")) return "transferencia_arquivo";
  return normalized.includes("carga") ? "carga" : "outro";
}

const preenchidos = (valores: string[]) => valores.map((valor) => valor.trim()).filter(Boolean);
const simNao = (valor: Escolha) => (valor ? "Sim" : "Não");
const numerar = (rotulo: string, valores: string[]) =>
  preenchidos(valores).map((valor, index) => `${rotulo} ${index + 1}: ${valor}`);

export function montarDescricao(form: NovoChamadoForm) {
  const area = `Tipo de area: ${form.areaTipo === "interna" ? "Interna" : "Externa"}\nArea: ${form.areaNome}`;
  const complemento = pedeComplemento(form.tipo)
    ? [
        `Possui usuarios: ${simNao(form.possuiUsuarios)}`,
        ...(form.possuiUsuarios ? numerar("Usuario", form.usuarios) : []),
        `Possui senha: ${simNao(form.possuiSenha)}`,
        `Possui link: ${simNao(form.possuiLinks)}`,
        ...(form.possuiLinks ? numerar("Link", form.links) : []),
        "Possui caminhos: Sim",
        ...numerar("Caminho", form.caminhos),
      ].join("\n")
    : "";
  return [area, `Tipo de solicitacao: ${form.tipoNome}`, form.descricao.trim(), complemento].filter(Boolean).join("\n\n");
}

export function validarNovoChamado(form: NovoChamadoForm) {
  if (!form.areaTipo) return "Selecione se a área é interna ou externa antes de registrar.";
  if (!form.areaId) return "Selecione a área responsável antes de registrar.";
  if (!form.tipoId) return "Selecione o tipo de solicitação antes de registrar.";
  if (!form.titulo.trim()) return "Preencha o título do chamado antes de registrar.";
  if (!form.descricao.trim()) return "Preencha a descrição do chamado antes de registrar.";
  if (form.evidencia.length > MAX_EVIDENCIAS) return `Envie no máximo ${MAX_EVIDENCIAS} arquivos de evidência.`;
  if (!pedeComplemento(form.tipo)) return "";

  if (form.possuiUsuarios === null) return "Informe se a solicitação possui usuários.";
  if (form.possuiSenha === null) return "Informe se a solicitação possui senhas.";
  if (form.possuiLinks === null) return "Informe se a solicitação possui links.";
  if (form.possuiUsuarios && !preenchidos(form.usuarios).length) return "Preencha ao menos um usuário.";
  if (form.possuiLinks && !preenchidos(form.links).length) return "Preencha ao menos um link.";
  if (!preenchidos(form.caminhos).length) return "Preencha ao menos um caminho.";
  return "";
}
