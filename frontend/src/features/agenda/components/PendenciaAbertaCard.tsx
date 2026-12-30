import { formatDate } from "@/lib/dates";
import type { AgendaPendenciaAberta } from "@/services/agendaApi";

import { horaCurta } from "../model/visita";
import { SeloDestaque, SeloPendencia } from "./Selos";

type PendenciaAbertaCardProps = { pendencia: AgendaPendenciaAberta; onOpen: () => void };

export default function PendenciaAbertaCard({ pendencia, onOpen }: PendenciaAbertaCardProps) {
  return (
    <button
      type="button"
      onClick={onOpen}
      className="agenda-pressable block w-full cursor-pointer rounded-xl border border-border bg-secondary/35 p-4 text-left text-foreground hover:border-primary/60"
    >
      <span className="flex flex-wrap items-center gap-2">
        <SeloDestaque>
          {formatDate(pendencia.date)} {horaCurta(pendencia.horario_entrada)}
        </SeloDestaque>
        <SeloPendencia>Pendente</SeloPendencia>
      </span>
      <strong className="mt-3 block text-sm">{pendencia.carteira}</strong>
      <span className="mt-1 block whitespace-pre-wrap text-sm">{pendencia.descricao}</span>
      {pendencia.responsavel ? (
        <span className="mt-1 block text-xs text-muted-foreground">Responsável: {pendencia.responsavel}</span>
      ) : null}
    </button>
  );
}
