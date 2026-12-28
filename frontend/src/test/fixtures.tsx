import { render } from "@testing-library/react";
import { ReactElement } from "react";
import { MemoryRouter } from "react-router-dom";

import { AuthProvider } from "@/contexts/AuthContext";
import { ToastProvider } from "@/contexts/ToastContext";
import type { Visita } from "@/services/agendaApi";
import type { Usuario } from "@/services/authApi";
import type { Chamado } from "@/services/chamadosApi";

export const usuario: Usuario = {
  nm_login: "pessoa.teste",
  nm_colaborador: "Pessoa de Teste",
  nu_cpf_colaborador: "00000000191",
  nm_funcao: "Analista",
  desc_funcao: "Analista",
  centro_custo: "Operação",
  email: "pessoa.teste@example.com",
  status: 1,
  grupos: ["GESTAO OPERACIONAL"],
};

export function criarChamado(patch: Partial<Chamado> = {}): Chamado {
  return {
    id: 1,
    titulo: "Ajustar relatório diário",
    descricao: "Tipo de area: Interna\nArea: Operações\n\nTipo de solicitacao: Outro\n\nO relatório não abre.",
    status: "open",
    prioridade: "medium",
    criado_em: "2026-05-04 09:00:00",
    atualizado_em: "2026-05-04 09:00:00",
    cpf_solicitante: usuario.nu_cpf_colaborador,
    solicitante: usuario.nm_colaborador,
    setor_solicitante: "Operação",
    possui_evidencia: false,
    evidencia_nome: "",
    evidencia_mime: "",
    evidencia_tamanho: 0,
    ...patch,
  };
}

export function criarVisita(patch: Partial<Visita> = {}): Visita {
  return {
    id: 1,
    date: "2026-05-10",
    horario_entrada: "09:00:00",
    horario_saida: "10:30:00",
    carteira: "Carteira Alfa",
    motivo_visita: "<p>Alinhamento mensal</p>",
    status_visita: "AGENDADA",
    pendencias: [],
    participantes: [],
    login_criacao: usuario.nm_login,
    nome_criacao: usuario.nm_colaborador,
    created_at: "2026-05-01 08:00:00",
    updated_at: null,
    ...patch,
  };
}

/** Monta a tela com os mesmos provedores do aplicativo. */
export function renderTela(tela: ReactElement, rota = "/") {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[rota]}>{tela}</MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}
