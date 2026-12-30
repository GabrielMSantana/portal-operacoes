import type { Participante, TipoParticipante } from "@/services/agendaApi";

import Botao from "../Botao";
import CampoTexto from "../campos/CampoTexto";
import { Painel } from "../Layout";

const TEXTOS: Record<TipoParticipante, { titulo: string; nome: string; cargo: string; exemplo: string }> = {
  INTERNO: {
    titulo: "Participante interno",
    nome: "Nome do colaborador",
    cargo: "Área / cargo",
    exemplo: "Ex.: TI, Operações",
  },
  EXTERNO: {
    titulo: "Participante externo",
    nome: "Nome do cliente",
    cargo: "Empresa / cargo",
    exemplo: "Ex.: Gerente, Analista",
  },
};

type ListaParticipantesProps = { itens: Participante[]; onChange: (itens: Participante[]) => void };

export default function ListaParticipantes({ itens, onChange }: ListaParticipantesProps) {
  const adicionar = (tipo: TipoParticipante) => onChange([...itens, { tipo, nome: "" }]);
  const alterar = (index: number, patch: Partial<Participante>) =>
    onChange(itens.map((item, position) => (position === index ? { ...item, ...patch } : item)));

  return (
    <Painel
      titulo="Participantes"
      acoes={
        <>
          <Botao variante="contorno" pequeno onClick={() => adicionar("INTERNO")}>
            Adicionar interno
          </Botao>
          <Botao variante="contorno" pequeno onClick={() => adicionar("EXTERNO")}>
            Adicionar externo
          </Botao>
        </>
      }
    >
      {itens.length ? null : <p className="m-0 text-sm text-muted-foreground">Nenhum participante adicionado.</p>}
      <div className="grid gap-3">
        {itens.map((item, index) => {
          const textos = TEXTOS[item.tipo];
          return (
            <fieldset key={index} className="m-0 grid gap-3 rounded-xl border border-border bg-card/50 p-3">
              <div className="flex items-center justify-between gap-3">
                <strong className="text-sm">{textos.titulo}</strong>
                <Botao
                  variante="perigo"
                  pequeno
                  aria-label={`Remover participante ${index + 1}`}
                  onClick={() => onChange(itens.filter((_, position) => position !== index))}
                >
                  Remover
                </Botao>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <CampoTexto
                  rotulo="Nome"
                  value={item.nome}
                  placeholder={textos.nome}
                  onChange={(nome) => alterar(index, { nome })}
                />
                <CampoTexto
                  rotulo={textos.cargo}
                  value={item.area_cargo ?? ""}
                  placeholder={textos.exemplo}
                  onChange={(area_cargo) => alterar(index, { area_cargo })}
                />
              </div>
              <CampoTexto
                rotulo="Observação"
                linhas={2}
                value={item.observacao ?? ""}
                placeholder="Detalhes adicionais desse participante."
                onChange={(observacao) => alterar(index, { observacao })}
              />
            </fieldset>
          );
        })}
      </div>
    </Painel>
  );
}
