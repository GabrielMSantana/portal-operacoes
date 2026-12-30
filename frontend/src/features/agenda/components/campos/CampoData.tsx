import { addMonths, isSameMonth } from "date-fns";
import { useState } from "react";

import { formatDate, parseApiDate, toDateInput } from "@/lib/dates";

import { DIAS_SEMANA, dataPorExtenso, diasDoMes, nomeDoMes } from "../../model/calendario";
import Botao from "../Botao";
import { CampoFlutuante, Navegacao, Opcao } from "./CampoFlutuante";

type CampoDataProps = { rotulo: string; value: string; onChange: (value: string) => void };

function CalendarioPopup({ value, onEscolher }: { value: string; onEscolher: (value: string) => void }) {
  const [mes, setMes] = useState(() => parseApiDate(value) ?? new Date());
  const hoje = toDateInput();

  return (
    <>
      <Navegacao
        titulo={nomeDoMes(mes)}
        anterior="Mês anterior"
        proximo="Próximo mês"
        onMover={(passo) => setMes(addMonths(mes, passo))}
      />
      <div className="grid grid-cols-7 gap-1 text-center text-[11px] text-muted-foreground" aria-hidden="true">
        {DIAS_SEMANA.map((dia, index) => (
          <span key={index}>{dia}</span>
        ))}
      </div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {diasDoMes(mes).map((dia) => {
          const key = toDateInput(dia);
          return (
            <Opcao
              key={key}
              rotulo={dataPorExtenso(dia)}
              selecionada={key === value}
              onClick={() => onEscolher(key)}
              className={`px-0 py-1 ${isSameMonth(dia, mes) ? "" : "opacity-45"} ${key === hoje ? "underline" : ""}`}
            >
              {dia.getDate()}
            </Opcao>
          );
        })}
      </div>
      <div className="mt-2 flex justify-between">
        <Botao variante="contorno" pequeno onClick={() => onEscolher(hoje)}>
          Hoje
        </Botao>
        <Botao pequeno onClick={() => onEscolher("")}>
          Limpar
        </Botao>
      </div>
    </>
  );
}

export default function CampoData({ rotulo, value, onChange }: CampoDataProps) {
  return (
    <CampoFlutuante
      rotulo={rotulo}
      texto={value ? formatDate(value) : "Selecione uma data"}
      icone="calendario"
      larguraPainel="w-80 max-h-none"
      painel={(fechar) => (
        <CalendarioPopup
          value={value}
          onEscolher={(data) => {
            onChange(data);
            fechar();
          }}
        />
      )}
    />
  );
}
