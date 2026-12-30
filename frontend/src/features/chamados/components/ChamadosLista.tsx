import SegmentedControl from "@/components/ui/SegmentedControl";
import { formatShortDateTime } from "@/lib/dates";
import type { Chamado } from "@/services/chamadosApi";

import type { ChamadosState, EscopoFila } from "../hooks/useChamados";
import { parseControle, parseSolicitacao } from "../model/descricao";
import { SeloEtapa, SeloPrioridade } from "./Selos";

const ESCOPOS: Array<{ value: EscopoFila; label: string }> = [
  { value: "all", label: "Todos chamados" },
  { value: "mine", label: "Meus chamados" },
];

type ChamadoCardProps = {
  chamado: Chamado;
  atendimento: boolean;
  ativo: boolean;
  onOpen: () => void;
};

function ChamadoCard({ chamado, atendimento, ativo, onOpen }: ChamadoCardProps) {
  const { responsavelNome, plataforma } = parseControle(chamado.descricao);

  return (
    <button className={`chamado-card${ativo ? " chamado-card--active" : ""}`} type="button" onClick={onOpen}>
      <span className="chamado-card__top">
        <strong className="chamado-card__title">{chamado.titulo}</strong>
        <span className="chamado-card__badges">
          {atendimento ? <SeloPrioridade chamado={chamado} /> : null}
          <SeloEtapa chamado={chamado} />
        </span>
      </span>
      <span className="chamado-card__description">{parseSolicitacao(chamado.descricao).textoPrincipal || "-"}</span>
      <span className="chamado-card__meta">
        <span>Solicitante: {chamado.solicitante}</span>
        <span>Setor: {chamado.setor_solicitante || "Não informado"}</span>
        <span>Aberto em: {formatShortDateTime(chamado.criado_em)}</span>
        <span>Responsável: {responsavelNome || "Não atribuído"}</span>
        {atendimento ? <span>Plataforma: {plataforma || "Não definida"}</span> : null}
        <span>Última atualização: {formatShortDateTime(chamado.atualizado_em || chamado.criado_em)}</span>
      </span>
    </button>
  );
}

type ChamadosListaProps = {
  state: ChamadosState;
  onOpen: (chamadoId: number) => void;
  onCreate: () => void;
};

export default function ChamadosLista({ state, onOpen, onCreate }: ChamadosListaProps) {
  const { visiveis, emFoco, visao, escopo, setEscopo } = state;
  const atendimento = visao === "atendimento";

  return (
    <section className="surface-card">
      <div className="section-header">
        <div>
          <h2>{atendimento ? "Fila de atendimento" : "Meus chamados"}</h2>
          <p className="muted">
            {atendimento
              ? "Receba, priorize e acompanhe os chamados enviados para o time de desenvolvimento."
              : "Acompanhe seus chamados e consulte rapidamente o status de cada um."}
          </p>
        </div>
        {atendimento ? (
          <SegmentedControl label="Escopo da fila" options={ESCOPOS} value={escopo} onChange={setEscopo} />
        ) : (
          <button className="button" type="button" onClick={onCreate}>
            Novo chamado
          </button>
        )}
      </div>
      {visiveis.length ? (
        <ul className="chamados-list">
          {visiveis.map((item) => (
            <li key={item.id}>
              <ChamadoCard
                chamado={item}
                atendimento={atendimento}
                ativo={emFoco?.id === item.id}
                onOpen={() => onOpen(item.id)}
              />
            </li>
          ))}
        </ul>
      ) : (
        <div className="empty-state">Nenhum chamado encontrado para os filtros aplicados.</div>
      )}
    </section>
  );
}
