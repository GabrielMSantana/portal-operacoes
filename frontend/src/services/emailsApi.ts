import { httpClient } from "./httpClient";

export type EmailFiltros = {
  carteiras: Array<{ id: number | string; nome: string }>;
  grupos: string[];
  canais: string[];
  status: string[];
};

export type EmailDetalhe = {
  id: number;
  id_cliente: number;
  id_cedente: number;
  nm_carteira: string;
  grupo: string;
  canal: string;
  email_cliente: string;
  email_empresa: string;
  id_template: string;
  variaveis_json: string;
  status: string;
  dt_inclusao: string;
  dt_envio: string;
};

export type EmailDashboard = {
  resumo: {
    total_envios: number;
    tempo_medio_envio: number;
    taxa_sucesso_pct: number;
    taxa_erro_pct: number;
  };
  envios_por_semana: Array<{ periodo: string; total_envios: number }>;
  envios_por_mes: Array<{ periodo: string; total_envios: number }>;
  envios_por_carteira: Array<{ carteira: string; total_envios: number }>;
  envios_por_grupo: Array<{ grupo: string; total_envios: number }>;
  envios_por_canal: Array<{ canal: string; total_envios: number }>;
  templates: Array<{ id_template: string; total_envios: number }>;
  detalhes: EmailDetalhe[];
};

const BASE = "/emails";

export async function listarEmailFiltros() {
  const { data } = await httpClient.get<EmailFiltros>(`${BASE}/filtros`);
  return data;
}

export async function consultarEmailDashboard(params: URLSearchParams, includeDetails = false) {
  const query = new URLSearchParams(params);
  if (includeDetails) {
    query.set("include_details", "true");
  }
  const { data } = await httpClient.get<EmailDashboard>(`${BASE}/dashboard`, { params: query });
  return data;
}
