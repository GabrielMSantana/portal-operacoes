import { useMemo, useState } from "react";

import type { Chamado } from "@/services/chamadosApi";

import { exigeDataPrevista, exigeImpedimento, type AtendimentoForm, type EtapaAtendimento } from "../model/atendimento";
import { etapaDoChamado, parseControle, parseHistorico } from "../model/descricao";

function formAtual(chamado: Chamado): AtendimentoForm {
  return { ...parseControle(chamado.descricao), etapa: etapaDoChamado(chamado), prioridade: chamado.prioridade };
}

export function useAtendimentoForm(chamado: Chamado) {
  const historico = useMemo(() => parseHistorico(chamado.descricao), [chamado.descricao]);
  const [form, setForm] = useState(() => formAtual(chamado));
  const [indiceEditado, setIndiceEditado] = useState<number | null>(null);

  function alterar(patch: Partial<AtendimentoForm>) {
    setForm((current) => ({ ...current, ...patch }));
  }

  /** Trocar a etapa descarta os campos que só fazem sentido na anterior. */
  function alterarEtapa(etapa: EtapaAtendimento) {
    setForm((current) => ({
      ...current,
      etapa,
      dataPrevista: exigeDataPrevista(etapa) ? current.dataPrevista : "",
      impedimento: exigeImpedimento(etapa) ? current.impedimento : "",
    }));
  }

  function reiniciar(atual: Chamado) {
    setIndiceEditado(null);
    setForm(formAtual(atual));
  }

  function editarRegistro(indice: number | null) {
    const registro = indice === null ? undefined : historico[indice];
    if (!registro) {
      reiniciar(chamado);
      return;
    }
    const { data: _data, autor: _autor, ...campos } = registro;
    setIndiceEditado(indice);
    setForm(campos);
  }

  return { form, historico, indiceEditado, alterar, alterarEtapa, editarRegistro, reiniciar };
}

export type AtendimentoFormState = ReturnType<typeof useAtendimentoForm>;
