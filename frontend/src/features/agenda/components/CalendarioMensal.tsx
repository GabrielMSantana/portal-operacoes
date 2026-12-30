import { addMonths, isSameMonth } from "date-fns";

import { parseApiDate, toDateInput } from "@/lib/dates";
import type { Visita } from "@/services/agendaApi";

import { DIAS_SEMANA, dataPorExtenso, diasDoMes, nomeDoMes } from "../model/calendario";
import Botao from "./Botao";
import { Navegacao } from "./campos/CampoFlutuante";
import { Cartao } from "./Layout";
import { PontoStatus } from "./Selos";

type CalendarioMensalProps = {
  mes: Date;
  selecionado: string;
  visitasPorDia: Map<string, Visita[]>;
  onMes: (mes: Date) => void;
  onSelecionar: (dia: string) => void;
};

export default function CalendarioMensal({ mes, selecionado, visitasPorDia, onMes, onSelecionar }: CalendarioMensalProps) {
  const hoje = toDateInput();

  return (
    <Cartao>
      <Navegacao
        titulo={nomeDoMes(mes)}
        anterior="Mês anterior"
        proximo="Próximo mês"
        onMover={(passo) => onMes(addMonths(mes, passo))}
      />
      <div className="my-3 text-center text-xs text-muted-foreground">
        <Botao variante="contorno" pequeno onClick={() => onSelecionar(hoje)}>
          Hoje
        </Botao>
        <p className="m-0 mt-2">{dataPorExtenso(parseApiDate(selecionado) ?? new Date())}</p>
      </div>
      <div className="grid grid-cols-7 text-center text-xs text-muted-foreground" aria-hidden="true">
        {DIAS_SEMANA.map((dia, index) => (
          <span key={index} className="py-2">
            {dia}
          </span>
        ))}
      </div>
      <div className="grid grid-cols-7 gap-y-1">
        {diasDoMes(mes).map((dia) => {
          const key = toDateInput(dia);
          const visitas = visitasPorDia.get(key) ?? [];
          const status = [...new Set(visitas.map((visita) => visita.status_visita))].slice(0, 3);
          return (
            <button
              key={key}
              type="button"
              aria-label={`${dataPorExtenso(dia)}${visitas.length ? `, ${visitas.length} visita(s)` : ""}`}
              aria-pressed={key === selecionado}
              aria-current={key === hoje ? "date" : undefined}
              onClick={() => onSelecionar(key)}
              className={[
                "group flex h-10 cursor-pointer flex-col items-center gap-1 border-0 bg-transparent p-0 text-sm font-semibold",
                isSameMonth(dia, mes) ? "text-foreground" : "text-muted-foreground/60",
              ].join(" ")}
            >
              <span
                className={[
                  "flex h-7 w-7 items-center justify-center rounded-full",
                  key === selecionado
                    ? "bg-accent text-white"
                    : key === hoje
                      ? "text-primary"
                      : "group-hover:bg-secondary",
                ].join(" ")}
              >
                {dia.getDate()}
              </span>
              <span className="flex h-1.5 gap-0.5">
                {status.map((item) => (
                  <PontoStatus key={item} status={item} />
                ))}
              </span>
            </button>
          );
        })}
      </div>
    </Cartao>
  );
}
