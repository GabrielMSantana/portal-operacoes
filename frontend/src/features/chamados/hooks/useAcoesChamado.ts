import { useState } from "react";

import { marcarChamadoComoVisto } from "@/components/layout/shellAlerts";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { atualizarChamado, excluirChamado, type Chamado } from "@/services/chamadosApi";
import { getApiError } from "@/services/httpClient";

import { ETAPAS, type AtendimentoForm } from "../model/atendimento";
import { adicionarInteracao, atualizarResumo, registrarAtendimento } from "../model/descricao";

export type AcaoChamado = "" | "atendimento" | "retorno" | "resumo" | "excluir";

type Alteracao = {
  acao: Exclude<AcaoChamado, "" | "excluir">;
  payload: Parameters<typeof atualizarChamado>[1];
  sucesso: string;
  erro: string;
};

export function useAcoesChamado(chamado: Chamado, onUpdated: (chamado: Chamado) => void, onDeleted: (id: number) => void) {
  const { user } = useAuth();
  const toast = useToast();
  const [acao, setAcao] = useState<AcaoChamado>("");
  const autor = user?.nm_colaborador || user?.nm_login || "Usuário do portal";

  async function alterar({ acao: atual, payload, sucesso, erro }: Alteracao) {
    setAcao(atual);
    try {
      const atualizado = await atualizarChamado(chamado.id, payload);
      if (user) marcarChamadoComoVisto(user.nm_login, atualizado);
      onUpdated(atualizado);
      toast.success(sucesso, `Chamado #${atualizado.id} atualizado com sucesso.`);
      return atualizado;
    } catch (error) {
      toast.error("Falha ao salvar", getApiError(error, erro));
      return null;
    } finally {
      setAcao("");
    }
  }

  function salvarAtendimento(form: AtendimentoForm, indiceEditado: number | null) {
    const { descricao, etapa, prioridade } = registrarAtendimento(chamado.descricao, form, autor, indiceEditado);
    return alterar({
      acao: "atendimento",
      payload: { status: ETAPAS[etapa].status, prioridade, descricao },
      sucesso: "Chamado atualizado",
      erro: "Não foi possível atualizar o chamado.",
    });
  }

  const enviarRetorno = (mensagem: string) =>
    alterar({
      acao: "retorno",
      payload: { descricao: adicionarInteracao(chamado.descricao, mensagem, autor) },
      sucesso: "Informações enviadas",
      erro: "Não foi possível enviar as informações para o chamado.",
    });

  const salvarResumo = (resumo: string) =>
    alterar({
      acao: "resumo",
      payload: { descricao: atualizarResumo(chamado.descricao, resumo) },
      sucesso: "Resumo atualizado",
      erro: "Não foi possível salvar a alteração do chamado.",
    });

  async function excluir() {
    setAcao("excluir");
    try {
      await excluirChamado(chamado.id);
      toast.success("Chamado excluído", `Chamado #${chamado.id} removido com sucesso.`);
      onDeleted(chamado.id);
    } catch (error) {
      toast.error("Falha ao excluir", getApiError(error, "Não foi possível excluir o chamado."));
      setAcao("");
    }
  }

  return { acao, salvarAtendimento, enviarRetorno, salvarResumo, excluir };
}

export type AcoesChamado = ReturnType<typeof useAcoesChamado>;
