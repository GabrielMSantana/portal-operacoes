import { useCallback, useEffect, useState } from "react";

import { useToast } from "@/contexts/ToastContext";
import {
  excluirVisita,
  listarCarteiras,
  listarPendenciasAbertas,
  listarVisitas,
  resolverPendencia,
  salvarVisita,
  type AgendaPendenciaAberta,
  type Carteira,
  type Visita,
  type VisitaPayload,
} from "@/services/agendaApi";
import { getApiError } from "@/services/httpClient";

import { ordenarVisitas } from "../model/visita";

export function useAgenda() {
  const toast = useToast();
  const [visitas, setVisitas] = useState<Visita[]>([]);
  const [pendencias, setPendencias] = useState<AgendaPendenciaAberta[]>([]);
  const [carteiras, setCarteiras] = useState<Carteira[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const recarregarVisitas = useCallback(async () => {
    try {
      setVisitas(ordenarVisitas(await listarVisitas()));
      setError("");
    } catch (requestError) {
      setError(getApiError(requestError, "Não foi possível carregar as visitas."));
    } finally {
      setLoading(false);
    }
  }, []);

  // Pendências e carteiras são apoio: a falha delas não impede o uso da agenda.
  const recarregarPendencias = useCallback(async () => {
    setPendencias(await listarPendenciasAbertas().catch(() => []));
  }, []);

  const recarregar = useCallback(async () => {
    await Promise.all([recarregarVisitas(), recarregarPendencias()]);
  }, [recarregarVisitas, recarregarPendencias]);

  useEffect(() => {
    void recarregar();
    listarCarteiras()
      .then(setCarteiras)
      .catch(() => setCarteiras([]));
  }, [recarregar]);

  /** Executa a ação e avisa o resultado; devolve `true` quando deu certo. */
  async function executar(acao: () => Promise<unknown>, sucesso: string, erro: string) {
    try {
      await acao();
    } catch (requestError) {
      toast.error("Agenda", getApiError(requestError, erro));
      return false;
    }
    toast.success("Agenda", sucesso);
    await recarregar();
    return true;
  }

  return {
    visitas,
    pendencias,
    carteiras,
    loading,
    error,
    salvar: (payload: VisitaPayload, visitaId?: number) =>
      executar(() => salvarVisita(payload, visitaId), "Visita salva com sucesso.", "Não foi possível salvar a visita."),
    excluir: (visitaId: number) =>
      executar(() => excluirVisita(visitaId), "Visita excluída.", "Não foi possível excluir a visita."),
    resolver: (visitaId: number, pendenciaId: number) =>
      executar(
        () => resolverPendencia(visitaId, pendenciaId),
        "Pendência resolvida.",
        "Não foi possível resolver a pendência.",
      ),
  };
}

export type AgendaState = ReturnType<typeof useAgenda>;
