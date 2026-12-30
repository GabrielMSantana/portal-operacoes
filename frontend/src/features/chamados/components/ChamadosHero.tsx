import SegmentedControl from "@/components/ui/SegmentedControl";

import type { ChamadosState, FiltroStatus, Visao } from "../hooks/useChamados";
import ResumoChamado from "./ResumoChamado";

const FILTROS: Array<{ value: FiltroStatus; label: string }> = [
  { value: "all", label: "Todos" },
  { value: "open", label: "Abertos" },
  { value: "in_progress", label: "Em andamento" },
  { value: "closed", label: "Fechados" },
];

const VISOES: Array<{ value: Visao; label: string }> = [
  { value: "atendimento", label: "Atendimento" },
  { value: "solicitante", label: "Solicitante" },
];

type ChamadosHeroProps = {
  state: ChamadosState;
  onOpen: (chamadoId: number) => void;
};

export default function ChamadosHero({ state, onOpen }: ChamadosHeroProps) {
  const { visao, setVisao, podeAtender, filtro, setFiltro, contagem } = state;

  return (
    <section className="surface-card chamados-hero">
      <div className="chamados-hero__intro">
        <p className="eyebrow">Operações</p>
        <div className="chamados-hero__title-row">
          <h1>Chamados</h1>
          {podeAtender ? (
            <SegmentedControl label="Alternar visualização" options={VISOES} value={visao} onChange={setVisao} />
          ) : null}
        </div>
        <p className="muted">
          {visao === "atendimento"
            ? "Triagem e acompanhamento das demandas com foco em leitura rápida, prioridade e resolução."
            : "Abra demandas com contexto claro, acompanhe retornos e mantenha suas solicitações em um fluxo único."}
        </p>
        <SegmentedControl
          label="Filtrar chamados por status"
          options={FILTROS.map((item) => ({ ...item, label: `${item.label} (${contagem[item.value]})` }))}
          value={filtro}
          onChange={setFiltro}
        />
      </div>
      <ResumoChamado state={state} onOpen={onOpen} />
    </section>
  );
}
