import { httpClient } from "./httpClient";

export type ChamadoStatus = "open" | "in_progress" | "closed";
export type ChamadoPrioridade = "low" | "medium" | "high" | "urgent";

export type Chamado = {
  id: number;
  titulo: string;
  descricao: string;
  status: ChamadoStatus;
  prioridade: ChamadoPrioridade;
  criado_em: string;
  atualizado_em: string;
  cpf_solicitante: string;
  solicitante: string;
  setor_solicitante: string;
  possui_evidencia: boolean;
  evidencia_nome: string;
  evidencia_mime: string;
  evidencia_tamanho: number;
};

export type ListaChamados = {
  itens: Chamado[];
  resumo: {
    total: number;
    abertos: number;
    em_andamento: number;
    fechados: number;
  };
  modo_gestao: boolean;
};

export type DemandaArea = { id_area: number; tp_area: string; nm_area: string };
export type DemandaPlataforma = { id_plataforma: number; nm_plataforma: string };
export type DemandaTipoSolicitacao = { id_tipo_solicitacao: number; nm_tipo_solicitacao: string };
export type NovoChamado = {
  titulo: string;
  descricao: string;
  tipo_solicitacao: "transferencia_arquivo" | "carga" | "outro";
  prioridade: ChamadoPrioridade;
  evidencia?: File[];
};

type Lista<T> = { itens: T[]; total: number };

export async function listarChamados() {
  const { data } = await httpClient.get<ListaChamados>("/chamados");
  return data;
}

export async function listarAreas() {
  const { data } = await httpClient.get<Lista<DemandaArea>>("/chamados/areas");
  return data.itens;
}

export async function listarPlataformas() {
  const { data } = await httpClient.get<Lista<DemandaPlataforma>>("/chamados/plataformas");
  return data.itens;
}

export async function criarPlataforma(nome: string) {
  const { data } = await httpClient.post<DemandaPlataforma>("/chamados/plataformas", { nm_plataforma: nome });
  return data;
}

export async function listarTiposSolicitacao() {
  const { data } = await httpClient.get<Lista<DemandaTipoSolicitacao>>("/chamados/tipos-solicitacao");
  return data.itens;
}

export async function criarChamado(payload: NovoChamado) {
  const formData = new FormData();
  formData.append("titulo", payload.titulo);
  formData.append("descricao", payload.descricao);
  formData.append("tipo_solicitacao", payload.tipo_solicitacao);
  formData.append("prioridade", payload.prioridade);
  payload.evidencia?.forEach((file) => formData.append("evidencia", file));
  const { data } = await httpClient.post<Chamado>("/chamados", formData);
  return data;
}

export async function atualizarChamado(
  chamadoId: number,
  payload: Partial<Pick<Chamado, "status" | "prioridade" | "descricao">>,
) {
  const { data } = await httpClient.patch<Chamado>(`/chamados/${chamadoId}`, payload);
  return data;
}

export async function excluirChamado(chamadoId: number) {
  await httpClient.delete(`/chamados/${chamadoId}`);
}

export async function baixarEvidencia(chamadoId: number) {
  const { data } = await httpClient.get<Blob>(`/chamados/${chamadoId}/evidencia`, { responseType: "blob" });
  return data;
}
