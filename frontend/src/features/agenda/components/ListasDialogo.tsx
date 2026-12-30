import type { AgendaPendenciaAberta, Visita } from "@/services/agendaApi";

import Botao from "./Botao";
import Dialogo from "./Dialogo";
import { Aviso } from "./Layout";
import PendenciaAbertaCard from "./PendenciaAbertaCard";
import VisitaCard from "./VisitaCard";

type ListaVisitasProps = {
  sobretitulo: string;
  titulo: string;
  vazio: string;
  visitas: Visita[];
  onOpen: (visita: Visita) => void;
  onLimpar?: () => void;
  onClose: () => void;
};

export function ListaVisitasDialogo({ sobretitulo, titulo, vazio, visitas, onOpen, onLimpar, onClose }: ListaVisitasProps) {
  return (
    <Dialogo
      sobretitulo={sobretitulo}
      titulo={titulo}
      largura="m"
      onClose={onClose}
      acoes={
        <>
          {onLimpar ? <Botao onClick={onLimpar}>Limpar filtros</Botao> : null}
          <Botao onClick={onClose}>Fechar</Botao>
        </>
      }
    >
      {visitas.length ? null : <Aviso>{vazio}</Aviso>}
      <div className="grid gap-3">
        {visitas.map((visita) => (
          <VisitaCard key={visita.id} visita={visita} comData onOpen={() => onOpen(visita)} />
        ))}
      </div>
    </Dialogo>
  );
}

type PendenciasDialogoProps = {
  pendencias: AgendaPendenciaAberta[];
  onOpen: (visitaId: number) => void;
  onClose: () => void;
};

export function PendenciasDialogo({ pendencias, onOpen, onClose }: PendenciasDialogoProps) {
  return (
    <Dialogo
      sobretitulo="Acompanhamento"
      titulo="Minhas pendências abertas"
      descricao="Itens pendentes das agendas criadas por você."
      largura="m"
      onClose={onClose}
      acoes={<Botao onClick={onClose}>Fechar</Botao>}
    >
      {pendencias.length ? null : <Aviso>Nenhuma pendência aberta para o seu usuário.</Aviso>}
      <div className="grid gap-3">
        {pendencias.map((pendencia) => (
          <PendenciaAbertaCard key={pendencia.id} pendencia={pendencia} onOpen={() => onOpen(pendencia.agenda_id)} />
        ))}
      </div>
    </Dialogo>
  );
}
