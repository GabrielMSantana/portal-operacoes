import type { Chamado } from "@/services/chamadosApi";

import { ETAPAS, PRIORIDADES } from "../model/atendimento";
import { etapaDoChamado, temPrioridadeDefinida } from "../model/descricao";

export function SeloEtapa({ chamado }: { chamado: Chamado }) {
  const { label, tom } = ETAPAS[etapaDoChamado(chamado)];
  return <span className={`status-pill status-pill--${tom}`}>{label}</span>;
}

export function SeloPrioridade({ chamado }: { chamado: Chamado }) {
  if (!temPrioridadeDefinida(chamado)) return null;
  const { label, tom } = PRIORIDADES[chamado.prioridade];
  return <span className={`status-pill status-pill--${tom}`}>{label}</span>;
}
