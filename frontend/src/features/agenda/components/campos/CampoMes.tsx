import { useState } from "react";

import { parseApiDate, toDateInput } from "@/lib/dates";

import { MESES, nomeDoMes } from "../../model/calendario";
import Botao from "../Botao";
import { CampoFlutuante, Navegacao, Opcao } from "./CampoFlutuante";

type CampoMesProps = { rotulo: string; value: string; onChange: (value: string) => void };

function MesesPopup({ value, onEscolher }: { value: string; onEscolher: (value: string) => void }) {
  const mesAtual = toDateInput().slice(0, 7);
  const [ano, setAno] = useState(Number((value || mesAtual).slice(0, 4)));

  return (
    <>
      <Navegacao
        titulo={String(ano)}
        anterior="Ano anterior"
        proximo="Próximo ano"
        onMover={(passo) => setAno(ano + passo)}
      />
      <div className="grid grid-cols-3 gap-1.5">
        {MESES.map((mes) => {
          const key = `${ano}-${mes.value}`;
          return (
            <Opcao key={key} selecionada={key === value} onClick={() => onEscolher(key)}>
              {mes.label}
            </Opcao>
          );
        })}
      </div>
      <div className="mt-2 flex justify-between">
        <Botao variante="contorno" pequeno onClick={() => onEscolher(mesAtual)}>
          Este mês
        </Botao>
        <Botao pequeno onClick={() => onEscolher("")}>
          Limpar
        </Botao>
      </div>
    </>
  );
}

export default function CampoMes({ rotulo, value, onChange }: CampoMesProps) {
  const mes = value ? parseApiDate(`${value}-01`) : null;
  return (
    <CampoFlutuante
      rotulo={rotulo}
      texto={mes ? nomeDoMes(mes) : "Todos os meses"}
      icone="calendario"
      larguraPainel="w-72 max-h-none"
      painel={(fechar) => (
        <MesesPopup
          value={value}
          onEscolher={(escolhido) => {
            onChange(escolhido);
            fechar();
          }}
        />
      )}
    />
  );
}
