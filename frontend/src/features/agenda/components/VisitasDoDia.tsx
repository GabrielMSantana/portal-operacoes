import { formatDate } from "@/lib/dates";
import type { Visita } from "@/services/agendaApi";

import Botao from "./Botao";
import { Aviso, Cartao, Sobretitulo } from "./Layout";
import { SeloDestaque } from "./Selos";
import VisitaCard from "./VisitaCard";

type VisitasDoDiaProps = {
  dia: string;
  visitas: Visita[];
  loading: boolean;
  error: string;
  onOpen: (visita: Visita) => void;
  onEditar: (visita: Visita) => void;
  onExcluir: (visita: Visita) => void;
};

export default function VisitasDoDia({ dia, visitas, loading, error, onOpen, onEditar, onExcluir }: VisitasDoDiaProps) {
  return (
    <Cartao>
      <div className="mb-4 flex items-center justify-between">
        <div>
          <Sobretitulo>Visitas do dia</Sobretitulo>
          <h2 className="m-0 mt-1 text-xl font-bold">{formatDate(dia)}</h2>
        </div>
        <SeloDestaque>{visitas.length}</SeloDestaque>
      </div>
      <div className="grid gap-3">
        {error ? <Aviso erro>{error}</Aviso> : null}
        {loading ? <Aviso>Carregando visitas...</Aviso> : null}
        {!loading && !error && !visitas.length ? <Aviso>Nenhuma visita nesta data.</Aviso> : null}
        {visitas.map((visita) => (
          <VisitaCard
            key={visita.id}
            visita={visita}
            onOpen={() => onOpen(visita)}
            acoes={
              <>
                <Botao pequeno onClick={() => onEditar(visita)}>
                  Editar
                </Botao>
                <Botao pequeno variante="perigo" onClick={() => onExcluir(visita)}>
                  Excluir
                </Botao>
              </>
            }
          />
        ))}
      </div>
    </Cartao>
  );
}
