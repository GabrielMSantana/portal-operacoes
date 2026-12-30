import { formatShortDateTime } from "@/lib/dates";

import type { ChamadosState } from "../hooks/useChamados";
import { temPrioridadeDefinida } from "../model/descricao";
import { SeloEtapa, SeloPrioridade } from "./Selos";

type ResumoChamadoProps = {
  state: ChamadosState;
  onOpen: (chamadoId: number) => void;
};

/** Cartão que percorre os chamados visíveis sem sair do topo da página. */
export default function ResumoChamado({ state, onOpen }: ResumoChamadoProps) {
  const { emFoco, visiveis, setFocoId, visao, loading, recarregar } = state;
  const atendimento = visao === "atendimento";
  const index = emFoco ? visiveis.indexOf(emFoco) : -1;

  return (
    <article className="chamados-resumo" aria-label="Chamado em foco">
      <div className="chamados-resumo__header">
        <button
          className="icon-button"
          type="button"
          aria-label="Chamado anterior"
          disabled={index <= 0}
          onClick={() => setFocoId(visiveis[index - 1].id)}
        >
          ←
        </button>
        <div>
          <p className="eyebrow">{atendimento ? "Fila de atendimento" : "Acompanhamento rápido"}</p>
          <h2>{emFoco?.titulo ?? "Nenhum chamado em foco"}</h2>
        </div>
        <button
          className="icon-button"
          type="button"
          aria-label="Próximo chamado"
          disabled={index >= visiveis.length - 1}
          onClick={() => setFocoId(visiveis[index + 1].id)}
        >
          →
        </button>
      </div>

      {emFoco ? (
        <dl className="chamados-resumo__meta">
          {atendimento ? (
            <div>
              <dt>Solicitante</dt>
              <dd>{emFoco.solicitante}</dd>
            </div>
          ) : null}
          <div>
            <dt>Aberto em</dt>
            <dd>{formatShortDateTime(emFoco.criado_em)}</dd>
          </div>
          <div>
            <dt>Status</dt>
            <dd>
              <SeloEtapa chamado={emFoco} />
            </dd>
          </div>
          {atendimento && temPrioridadeDefinida(emFoco) ? (
            <div>
              <dt>Prioridade</dt>
              <dd>
                <SeloPrioridade chamado={emFoco} />
              </dd>
            </div>
          ) : emFoco.status === "closed" ? (
            <div>
              <dt>Finalizado em</dt>
              <dd>{formatShortDateTime(emFoco.atualizado_em || emFoco.criado_em)}</dd>
            </div>
          ) : null}
        </dl>
      ) : null}

      <div className="chamados-resumo__actions">
        <button className="button" type="button" disabled={!emFoco} onClick={() => emFoco && onOpen(emFoco.id)}>
          Visualizar
        </button>
        <button className="button button--secondary" type="button" onClick={() => void recarregar()} disabled={loading}>
          {loading ? "Atualizando..." : "Atualizar lista"}
        </button>
      </div>
    </article>
  );
}
