/**
 * Regras de acesso usadas apenas para montar menus e rotas.
 * Quem autoriza de fato é o backend: aqui a checagem é só conveniência de tela.
 */
const ADMIN = ["ADMINISTRADORES DE SISTEMA", "DESENVOLVIMENTO"];

export const GROUPS = {
  admin: ADMIN,
  agenda: [...ADMIN, "DIRETORIA", "GERENCIA", "COORDENACAO OPERACIONAL"],
  emailDashboard: [...ADMIN, "DIGITAL", "PLANEJAMENTO MIS DADOS", "DIRETORIA", "GERENCIA"],
  arquivos: [...ADMIN, "DIGITAL", "CRM", "PLANEJAMENTO MIS DADOS"],
  chamados: [
    ...ADMIN,
    "DIGITAL",
    "GESTAO OPERACIONAL",
    "COORDENACAO OPERACIONAL",
    "SEGURANCA INFRAESTRUTURA",
    "MARKETING",
    "PLANEJAMENTO MIS DADOS",
    "RH",
    "ADMINISTRATIVO",
    "CONTROL DESK",
    "CRM",
    "DIRETORIA",
    "GERENCIA",
    "FINANCEIRO",
    "JURIDICO",
    "QUALIDADE",
  ],
};

export function hasAnyGroup(userGroups: string[], allowedGroups: string[]) {
  return allowedGroups.some((group) => userGroups.includes(group));
}

/** Rotas sem grupos definidos ficam abertas para qualquer usuário autenticado. */
export function hasRouteAccess(userGroups: string[], allowedGroups?: string[]) {
  return !allowedGroups?.length || hasAnyGroup(userGroups, allowedGroups);
}
