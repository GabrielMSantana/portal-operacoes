import { ReactNode } from "react";

import { formatDate } from "@/lib/dates";
import { richTextToPlainText } from "@/lib/richText";
import type { Visita } from "@/services/agendaApi";

import { faixaHorario, rotuloUsuario, temPendenciaAberta } from "../model/visita";
import { SeloDestaque, SeloPendencia, SeloStatus } from "./Selos";

type VisitaCardProps = {
  visita: Visita;
  /** Mostra a data, para listas com vários dias. */
  comData?: boolean;
  selecionada?: boolean;
  acoes?: ReactNode;
  onOpen: () => void;
};

export default function VisitaCard({ visita, comData, selecionada, acoes, onOpen }: VisitaCardProps) {
  const autor = rotuloUsuario(visita.nome_criacao, visita.login_criacao);

  return (
    <article
      className={[
        "agenda-list-in rounded-xl border p-4 hover:border-primary/60",
        selecionada ? "border-primary bg-primary/10" : "border-border bg-secondary/35",
      ].join(" ")}
    >
      <button
        type="button"
        aria-pressed={selecionada}
        onClick={onOpen}
        className="block w-full cursor-pointer border-0 bg-transparent p-0 text-left text-foreground"
      >
        <span className="flex flex-wrap items-center gap-2">
          {comData ? <SeloDestaque>{formatDate(visita.date)}</SeloDestaque> : null}
          <SeloDestaque>{faixaHorario(visita)}</SeloDestaque>
          <SeloStatus status={visita.status_visita} />
          {temPendenciaAberta(visita) ? <SeloPendencia>Pendência aberta</SeloPendencia> : null}
        </span>
        <strong className="mt-3 block break-words text-base">{visita.carteira}</strong>
        <span className="mt-1 line-clamp-2 text-sm text-muted-foreground">
          {richTextToPlainText(visita.motivo_visita) || "Sem motivo informado"}
        </span>
        <span className="mt-2 block text-xs text-muted-foreground">
          {[visita.local_visita, autor && `Criado por ${autor}`].filter(Boolean).join(" · ")}
        </span>
      </button>
      {acoes ? <div className="mt-3 flex gap-2">{acoes}</div> : null}
    </article>
  );
}
