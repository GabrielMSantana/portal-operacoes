import FilterBar from "@/components/filters/FilterBar";
import type { EmailFiltros } from "@/services/emailsApi";

type EmailFiltrosFormProps = {
  filtros: EmailFiltros | null;
  params: URLSearchParams;
  loading: boolean;
  onSubmit: (params: URLSearchParams) => void;
};

type Opcao = { value: string; label: string };

function FiltroSelect({ name, label, todos, opcoes }: { name: string; label: string; todos: string; opcoes: Opcao[] }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select name={name} defaultValue="">
        <option value="">{todos}</option>
        {opcoes.map((opcao) => (
          <option key={opcao.value} value={opcao.value}>
            {opcao.label}
          </option>
        ))}
      </select>
    </label>
  );
}

const toOpcoes = (valores: string[] = []): Opcao[] => valores.map((valor) => ({ value: valor, label: valor }));

export default function EmailFiltrosForm({ filtros, params, loading, onSubmit }: EmailFiltrosFormProps) {
  return (
    <FilterBar
      title="Consolide a análise em uma única base"
      description="Aplique filtros unificados e alinhe indicadores, gráficos e detalhamento."
      onSubmit={(event) => {
        event.preventDefault();
        const entries = Array.from(new FormData(event.currentTarget), ([key, value]) => [key, String(value)]);
        onSubmit(new URLSearchParams(entries.filter(([, value]) => value)));
      }}
    >
      <label className="field">
        <span>Início</span>
        <input name="inicio" type="date" defaultValue={params.get("inicio") ?? ""} required />
      </label>
      <label className="field">
        <span>Fim</span>
        <input name="fim" type="date" defaultValue={params.get("fim") ?? ""} required />
      </label>
      <FiltroSelect
        name="carteira"
        label="Carteira"
        todos="Todas"
        opcoes={(filtros?.carteiras ?? []).map((item) => ({ value: String(item.id), label: `${item.nome} (${item.id})` }))}
      />
      <FiltroSelect name="grupo" label="Grupo" todos="Todos" opcoes={toOpcoes(filtros?.grupos)} />
      <FiltroSelect name="canal" label="Canal" todos="Todos" opcoes={toOpcoes(filtros?.canais)} />
      <FiltroSelect name="status" label="Status" todos="Todos" opcoes={toOpcoes(filtros?.status)} />
      <button className="button" type="submit" disabled={loading}>
        {loading ? "Consultando..." : "Aplicar filtros"}
      </button>
    </FilterBar>
  );
}
