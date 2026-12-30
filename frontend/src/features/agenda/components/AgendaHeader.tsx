import { useId, useState } from "react";

import type { Carteira, Visita } from "@/services/agendaApi";

import {
  FILTROS_VAZIOS,
  OPCOES_PENDENCIAS_FILTRO,
  OPCOES_STATUS_FILTRO,
  contarCarteiras,
  type FiltrosVisita,
} from "../model/visita";
import Botao from "./Botao";
import CampoCarteira from "./campos/CampoCarteira";
import CampoData from "./campos/CampoData";
import CampoSelect from "./campos/CampoSelect";
import { Sobretitulo } from "./Layout";

type AgendaHeaderProps = {
  visitasDoMes: Visita[];
  carteiras: Carteira[];
  filtros: FiltrosVisita;
  encontradas: number;
  onChange: (filtros: FiltrosVisita) => void;
  onAplicar: () => void;
};

function Indicador({ rotulo, valor }: { rotulo: string; valor: number }) {
  return (
    <div className="rounded-xl bg-secondary/35 px-4 py-2">
      <span className="block text-xs text-muted-foreground">{rotulo}</span>
      <strong className="mt-1 block text-sm">{valor}</strong>
    </div>
  );
}

export default function AgendaHeader({
  visitasDoMes,
  carteiras,
  filtros,
  encontradas,
  onChange,
  onAplicar,
}: AgendaHeaderProps) {
  const filtrosId = useId();
  const [aberto, setAberto] = useState(false);
  const temFiltros = Object.values(filtros).some((valor) => valor.trim());
  const alterar = (campo: keyof FiltrosVisita) => (valor: string) => onChange({ ...filtros, [campo]: valor });

  return (
    <header className="rounded-2xl border border-border bg-card p-5 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Sobretitulo>Painel operacional</Sobretitulo>
          <h1 className="m-0 mt-1 text-2xl font-bold">Agenda de visitas</h1>
          <p className="m-0 mt-1 text-sm text-muted-foreground">Planeje, registre e acompanhe as visitas de clientes.</p>
        </div>
        <div className="flex flex-wrap items-stretch gap-2">
          <Indicador rotulo="Visitas no mês" valor={visitasDoMes.length} />
          <Indicador rotulo="Carteiras" valor={contarCarteiras(visitasDoMes)} />
          <Botao variante="primario" aria-expanded={aberto} aria-controls={filtrosId} onClick={() => setAberto(!aberto)}>
            Filtros{temFiltros ? ` (${encontradas})` : ""}
          </Botao>
        </div>
      </div>

      {aberto ? (
        <div id={filtrosId} className="agenda-pop-in mt-4 border-t border-border pt-4">
          <p className="m-0 text-sm text-muted-foreground">
            {temFiltros ? `${encontradas} visita(s) encontrada(s).` : "Sem filtros aplicados."}
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
            <CampoData rotulo="Data inicial" value={filtros.inicio} onChange={alterar("inicio")} />
            <CampoData rotulo="Data final" value={filtros.fim} onChange={alterar("fim")} />
            <CampoCarteira carteiras={carteiras} value={filtros.carteira} onChange={alterar("carteira")} />
            <CampoSelect rotulo="Status" value={filtros.status} options={OPCOES_STATUS_FILTRO} onChange={alterar("status")} />
            <CampoSelect
              rotulo="Pendências"
              value={filtros.pendencias}
              options={OPCOES_PENDENCIAS_FILTRO}
              onChange={alterar("pendencias")}
            />
          </div>
          <div className="mt-4 flex justify-end gap-2">
            {temFiltros ? <Botao onClick={() => onChange(FILTROS_VAZIOS)}>Limpar filtros</Botao> : null}
            <Botao
              variante="primario"
              onClick={() => {
                setAberto(false);
                onAplicar();
              }}
            >
              Aplicar filtro
            </Botao>
          </div>
        </div>
      ) : null}
    </header>
  );
}
