import type { Pendencia } from "@/services/agendaApi";

import Botao from "../Botao";
import CampoTexto from "../campos/CampoTexto";
import { Painel } from "../Layout";

type ListaPendenciasProps = { itens: Pendencia[]; onChange: (itens: Pendencia[]) => void };

export default function ListaPendencias({ itens, onChange }: ListaPendenciasProps) {
  const alterar = (index: number, patch: Partial<Pendencia>) =>
    onChange(itens.map((item, position) => (position === index ? { ...item, ...patch } : item)));

  return (
    <Painel
      titulo="Pendências e próximos passos"
      acoes={
        <Botao variante="contorno" pequeno onClick={() => onChange([...itens, { descricao: "" }])}>
          Adicionar pendência
        </Botao>
      }
    >
      {itens.length ? null : <p className="m-0 text-sm text-muted-foreground">Nenhuma pendência adicionada.</p>}
      <div className="grid gap-3">
        {itens.map((item, index) => (
          <fieldset key={index} className="m-0 grid gap-3 rounded-xl border border-border bg-card/50 p-3">
            <div className="flex items-center justify-between gap-3">
              <strong className="text-sm">Pendência {index + 1}</strong>
              <Botao
                variante="perigo"
                pequeno
                aria-label={`Remover pendência ${index + 1}`}
                onClick={() => onChange(itens.filter((_, position) => position !== index))}
              >
                Remover
              </Botao>
            </div>
            <CampoTexto
              rotulo="Descrição"
              linhas={2}
              value={item.descricao}
              placeholder="Ex.: Ajustar o robô de envio"
              onChange={(descricao) => alterar(index, { descricao })}
            />
            <CampoTexto
              rotulo="Responsável"
              value={item.responsavel ?? ""}
              placeholder="Ex.: Desenvolvimento, Operações"
              onChange={(responsavel) => alterar(index, { responsavel })}
            />
            <CampoTexto
              rotulo="Observação"
              linhas={2}
              value={item.observacao ?? ""}
              placeholder="Detalhes adicionais dessa pendência."
              onChange={(observacao) => alterar(index, { observacao })}
            />
          </fieldset>
        ))}
      </div>
    </Painel>
  );
}
