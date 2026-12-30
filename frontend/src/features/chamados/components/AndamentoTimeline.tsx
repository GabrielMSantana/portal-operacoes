import type { Chamado } from "@/services/chamadosApi";

import { montarAndamento } from "../model/apresentacao";

type AndamentoTimelineProps = {
  chamado: Chamado;
  onEditar?: (indiceHistorico: number) => void;
};

export default function AndamentoTimeline({ chamado, onEditar }: AndamentoTimelineProps) {
  return (
    <section className="chamados-panel" aria-label="Andamento">
      <p className="eyebrow">Andamento</p>
      <ol className="chamados-timeline">
        {montarAndamento(chamado).map((evento, index) => {
          const { indiceHistorico } = evento;
          return (
            <li key={`${evento.data}-${index}`} className="chamados-timeline__item">
              <div className="chamados-timeline__heading">
                <strong>{evento.titulo}</strong>
                {onEditar && indiceHistorico !== null ? (
                  <button
                    className="button button--ghost-neutral"
                    type="button"
                    aria-label={`Editar andamento ${evento.titulo}`}
                    onClick={() => onEditar(indiceHistorico)}
                  >
                    Editar
                  </button>
                ) : null}
              </div>
              <p>{evento.descricao}</p>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
