import { useCallback, useEffect, useMemo, useState } from "react";

import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { toTimestamp } from "@/lib/dates";
import { listarChamados, type Chamado, type ChamadoStatus, type ListaChamados } from "@/services/chamadosApi";
import { getApiError } from "@/services/httpClient";

import { parseControle, statusParaFiltro } from "../model/descricao";

export type FiltroStatus = "all" | ChamadoStatus;
export type EscopoFila = "all" | "mine";
export type Visao = "atendimento" | "solicitante";

const somenteDigitos = (value = "") => value.replace(/\D/g, "");

export function useChamados() {
  const { user } = useAuth();
  const toast = useToast();
  const [response, setResponse] = useState<ListaChamados | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filtro, setFiltro] = useState<FiltroStatus>("all");
  const [escopo, setEscopo] = useState<EscopoFila>("all");
  const [visaoEscolhida, setVisao] = useState<Visao>("atendimento");
  const [focoId, setFocoId] = useState<number | null>(null);

  // Quem decide se o usuário atende chamados é o backend.
  const podeAtender = response?.modo_gestao ?? false;
  const visao: Visao = podeAtender ? visaoEscolhida : "solicitante";
  const login = (user?.nm_login ?? "").toLowerCase();
  const cpf = somenteDigitos(user?.nu_cpf_colaborador);

  const recarregar = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setResponse(await listarChamados());
    } catch (requestError) {
      const message = getApiError(requestError, "Não foi possível carregar os chamados.");
      setError(message);
      toast.error("Falha ao carregar", message);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void recarregar();
  }, [recarregar]);

  const base = useMemo(() => {
    const itens = response?.itens ?? [];
    if (!podeAtender) return itens;
    if (visao === "solicitante") return itens.filter((item) => somenteDigitos(item.cpf_solicitante) === cpf);
    if (escopo === "mine") {
      return itens.filter((item) => parseControle(item.descricao).responsavelLogin.toLowerCase() === login);
    }
    return itens;
  }, [response, podeAtender, visao, escopo, cpf, login]);

  const contagem = useMemo(() => {
    const totais: Record<FiltroStatus, number> = { all: base.length, open: 0, in_progress: 0, closed: 0 };
    base.forEach((item) => (totais[statusParaFiltro(item)] += 1));
    return totais;
  }, [base]);

  const visiveis = useMemo(
    () =>
      base
        .filter((item) => filtro === "all" || statusParaFiltro(item) === filtro)
        .sort((first, second) => toTimestamp(second.criado_em) - toTimestamp(first.criado_em)),
    [base, filtro],
  );

  const substituir = useCallback((chamado: Chamado) => {
    setResponse(
      (current) =>
        current && { ...current, itens: current.itens.map((item) => (item.id === chamado.id ? chamado : item)) },
    );
  }, []);

  const remover = useCallback((chamadoId: number) => {
    setResponse((current) => current && { ...current, itens: current.itens.filter((item) => item.id !== chamadoId) });
  }, []);

  return {
    todos: response?.itens ?? [],
    visiveis,
    contagem,
    loading,
    carregado: response !== null,
    error,
    filtro,
    setFiltro,
    escopo,
    setEscopo,
    visao,
    setVisao,
    podeAtender,
    emFoco: visiveis.find((item) => item.id === focoId) ?? visiveis[0] ?? null,
    setFocoId,
    recarregar,
    substituir,
    remover,
  };
}

export type ChamadosState = ReturnType<typeof useChamados>;
