import { httpClient } from "./httpClient";

export type StatusVisita = "AGENDADA" | "REALIZADA" | "CANCELADA" | "REAGENDADA";
export type TipoParticipante = "INTERNO" | "EXTERNO";

export type Pendencia = {
  id?: number | null;
  descricao: string;
  responsavel?: string | null;
  observacao?: string | null;
  status_pendencia?: string | null;
  login_resolucao?: string | null;
  data_resolucao?: string | null;
};

export type Participante = {
  id?: number | null;
  tipo: TipoParticipante;
  nome: string;
  area_cargo?: string | null;
  observacao?: string | null;
};

export type Visita = {
  id: number;
  date: string;
  horario_entrada: string;
  horario_saida: string;
  carteira: string;
  local_visita?: string | null;
  motivo_visita: string;
  status_visita: StatusVisita;
  resumo_visita?: string | null;
  o_que_foi_feito?: string | null;
  observacoes?: string | null;
  pendencias: Pendencia[];
  participantes: Participante[];
  login_criacao?: string | null;
  nome_criacao?: string | null;
  login_atualizacao?: string | null;
  login_envio_ata?: string | null;
  created_at: string;
  updated_at: string | null;
  data_envio_ata?: string | null;
};

export type VisitaPayload = Pick<
  Visita,
  | "date"
  | "horario_entrada"
  | "horario_saida"
  | "carteira"
  | "local_visita"
  | "motivo_visita"
  | "status_visita"
  | "resumo_visita"
  | "o_que_foi_feito"
  | "observacoes"
  | "pendencias"
  | "participantes"
>;

export type AgendaPendenciaAberta = {
  id: number;
  agenda_id: number;
  date: string;
  horario_entrada: string;
  horario_saida: string;
  carteira: string;
  motivo_visita: string;
  descricao: string;
  responsavel?: string | null;
  observacao?: string | null;
  status_pendencia?: string | null;
  created_at?: string | null;
};

export type Carteira = { id_cedente: number; nome_cedente: string };

export type EnvioAta = {
  html: string;
  pdf: Blob | null;
  /** Vazio usa a lista padrão configurada no servidor. */
  destinatarios: string[];
  anexos: File[];
};

const BASE = "/agenda";

export async function listarVisitas() {
  const { data } = await httpClient.get<Visita[]>(`${BASE}/notas`);
  return data;
}

export async function salvarVisita(payload: VisitaPayload, visitaId?: number) {
  const { data } = visitaId
    ? await httpClient.put<Visita>(`${BASE}/notas/${visitaId}`, payload)
    : await httpClient.post<Visita>(`${BASE}/notas`, payload);
  return data;
}

export async function excluirVisita(visitaId: number) {
  await httpClient.delete(`${BASE}/notas/${visitaId}`);
}

export async function resolverPendencia(visitaId: number, pendenciaId: number) {
  const { data } = await httpClient.patch<Visita>(`${BASE}/notas/${visitaId}/pendencias/${pendenciaId}/resolver`);
  return data;
}

export async function listarCarteiras() {
  const { data } = await httpClient.get<Carteira[]>(`${BASE}/carteiras`);
  return data;
}

export async function listarPendenciasAbertas() {
  const { data } = await httpClient.get<AgendaPendenciaAberta[]>(`${BASE}/pendencias-abertas`);
  return data;
}

export async function gerarAtaPdf(visitaId: number, html: string) {
  const { data } = await httpClient.post<Blob>(
    `${BASE}/notas/${visitaId}/ata-pdf`,
    { html },
    { responseType: "blob" },
  );
  return data;
}

export async function gerarRelatorioPdf(html: string) {
  const { data } = await httpClient.post<Blob>(`${BASE}/relatorio-pdf`, { html }, { responseType: "blob" });
  return data;
}

export async function enviarAta(visitaId: number, { html, pdf, destinatarios, anexos }: EnvioAta) {
  const formData = new FormData();
  formData.append("html", html);
  if (pdf) formData.append("pdf_ata", pdf, `ata-reuniao-${visitaId}.pdf`);
  if (destinatarios.length) formData.append("destinatarios", destinatarios.join(";"));
  anexos.forEach((file) => formData.append("arquivos", file));
  const { data } = await httpClient.post<{ enviado_em_formatado?: string; destino?: string }>(
    `${BASE}/notas/${visitaId}/enviar-ata`,
    formData,
  );
  return data;
}
