import type { EmailDashboard, EmailDetalhe } from "@/services/emailsApi";

export type Exportacao = {
  id: string;
  label: string;
  fileName: string;
  header: string[];
  getRows: (dashboard: EmailDashboard) => unknown[][];
  /** Os detalhes não vêm na consulta normal, então pedem uma busca extra. */
  requerDetalhes?: boolean;
};

const COLUNAS_DETALHE: Array<keyof EmailDetalhe> = [
  "id",
  "id_cliente",
  "id_cedente",
  "nm_carteira",
  "grupo",
  "canal",
  "email_cliente",
  "email_empresa",
  "id_template",
  "variaveis_json",
  "status",
  "dt_inclusao",
  "dt_envio",
];

export const EXPORTACOES: Exportacao[] = [
  {
    id: "detalhes",
    label: "Detalhes completos do período",
    fileName: "email-detalhes-periodo.csv",
    header: COLUNAS_DETALHE.map((coluna) => coluna.toUpperCase()),
    getRows: (dashboard) => dashboard.detalhes.map((row) => COLUNAS_DETALHE.map((coluna) => row[coluna])),
    requerDetalhes: true,
  },
  {
    id: "envios_semana",
    label: "Envios da semana",
    fileName: "email-envios-semana.csv",
    header: ["Período", "Total de envios"],
    getRows: (dashboard) => dashboard.envios_por_semana.map((row) => [row.periodo, row.total_envios]),
  },
  {
    id: "envios_mes",
    label: "Envios do mês",
    fileName: "email-envios-mes.csv",
    header: ["Período", "Total de envios"],
    getRows: (dashboard) => dashboard.envios_por_mes.map((row) => [row.periodo, row.total_envios]),
  },
  {
    id: "envios_carteira",
    label: "Envios por carteira",
    fileName: "email-envios-carteira.csv",
    header: ["Carteira", "Total de envios"],
    getRows: (dashboard) => dashboard.envios_por_carteira.map((row) => [row.carteira, row.total_envios]),
  },
  {
    id: "envios_grupo",
    label: "Envios por grupo",
    fileName: "email-envios-grupo.csv",
    header: ["Grupo", "Total de envios"],
    getRows: (dashboard) => dashboard.envios_por_grupo.map((row) => [row.grupo, row.total_envios]),
  },
  {
    id: "envios_canal",
    label: "Envios por canal",
    fileName: "email-envios-canal.csv",
    header: ["Canal", "Total de envios"],
    getRows: (dashboard) => dashboard.envios_por_canal.map((row) => [row.canal, row.total_envios]),
  },
  {
    id: "templates",
    label: "Templates mais usados",
    fileName: "email-templates.csv",
    header: ["ID do template", "Total de envios"],
    getRows: (dashboard) => dashboard.templates.map((row) => [row.id_template, row.total_envios]),
  },
];
