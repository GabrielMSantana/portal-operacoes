import { GROUPS } from "./permissions";

export type NavigationIcon = "home" | "shield" | "email" | "settings" | "folder" | "ticket" | "calendar" | "logout";

export type NavigationItem = {
  to: string;
  label: string;
  description: string;
  category: string;
  groups: string[];
  command: string;
  icon: NavigationIcon;
  sidebar?: boolean;
  sidebarGroup?: string;
  userMenu?: boolean;
};

export const APP_NAME = "Portal de Operações";

export const APP_DESCRIPTION =
  "Portal interno que centraliza chamados, agenda de visitas, troca de arquivos e indicadores de comunicação, com acesso controlado por grupo.";

export const navigationItems: NavigationItem[] = [
  {
    to: "/",
    label: "Visão operacional",
    description: APP_DESCRIPTION,
    category: "Workspace",
    groups: [],
    command: "@home",
    icon: "home",
    sidebar: true,
  },
  {
    to: "/perfil",
    label: "Perfil e segurança",
    description: "Gerencie identidade, contato e credenciais da conta atual.",
    category: "Workspace",
    groups: [],
    command: "@perfil",
    icon: "shield",
    userMenu: true,
  },
  {
    to: "/agenda",
    label: "Agenda",
    description: "Agende visitas, registre atas e acompanhe pendências.",
    category: "Operações",
    groups: GROUPS.agenda,
    command: "@agenda",
    icon: "calendar",
    sidebar: true,
  },
  {
    to: "/arquivos/importacao",
    label: "Importação",
    description: "Envie arquivos para as pastas compartilhadas da operação.",
    category: "Arquivos",
    groups: GROUPS.arquivos,
    command: "@arquivos-importacao",
    icon: "folder",
    sidebar: true,
    sidebarGroup: "Arquivos",
  },
  {
    to: "/arquivos/exportacao",
    label: "Exportação",
    description: "Navegue pelas pastas compartilhadas e baixe arquivos.",
    category: "Arquivos",
    groups: GROUPS.arquivos,
    command: "@arquivos-exportacao",
    icon: "folder",
    sidebar: true,
    sidebarGroup: "Arquivos",
  },
  {
    to: "/emails",
    label: "Painel de e-mails",
    description: "Monitore envios de e-mail e identifique desvios por carteira e canal.",
    category: "Analytics",
    groups: GROUPS.emailDashboard,
    command: "@emails",
    icon: "email",
    sidebar: true,
  },
  {
    to: "/chamados",
    label: "Chamados",
    description: "Registre demandas e acompanhe o atendimento do time de desenvolvimento.",
    category: "Operações",
    groups: GROUPS.chamados,
    command: "@chamados",
    icon: "ticket",
    sidebar: true,
  },
  {
    to: "/permissoes",
    label: "Permissões de usuários",
    description: "Gerencie grupos de acesso e mantenha usuários aderentes à governança.",
    category: "Administração",
    groups: GROUPS.admin,
    command: "@permissoes",
    icon: "settings",
    userMenu: true,
  },
];
