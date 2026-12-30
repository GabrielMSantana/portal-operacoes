import type { AgendaPendenciaAberta, Visita } from "@/services/agendaApi";

import Botao from "./Botao";
import { Cartao, Painel, Sobretitulo } from "./Layout";
import PendenciaAbertaCard from "./PendenciaAbertaCard";
import VisitaCard from "./VisitaCard";

type PainelLateralProps = {
  pendencias: AgendaPendenciaAberta[];
  proximas: Visita[];
  onNova: () => void;
  onExportar: () => void;
  onOpen: (visita: Visita) => void;
  onVerPendencias: () => void;
  onVerProximas: () => void;
};

type ChamadaProps = { sobretitulo: string; titulo: string; descricao: string; onClick: () => void };

function Chamada({ sobretitulo, titulo, descricao, onClick }: ChamadaProps) {
  return (
    <Cartao>
      <Sobretitulo>{sobretitulo}</Sobretitulo>
      <p className="m-0 mt-2 text-sm leading-5 text-muted-foreground">{descricao}</p>
      <Botao variante="primario" className="mt-3 w-full" onClick={onClick}>
        {titulo}
      </Botao>
    </Cartao>
  );
}

export default function PainelLateral({
  pendencias,
  proximas,
  onNova,
  onExportar,
  onOpen,
  onVerPendencias,
  onVerProximas,
}: PainelLateralProps) {
  return (
    <aside className="grid gap-4">
      <Chamada
        sobretitulo="Cadastro"
        titulo="Nova visita"
        descricao="Registre uma visita nova ou selecione uma visita do dia para editar os detalhes."
        onClick={onNova}
      />
      <Chamada
        sobretitulo="Relatórios"
        titulo="Exportar visitas"
        descricao="Gere a ata de uma visita ou um relatório em PDF por período, carteira e status."
        onClick={onExportar}
      />
      <Cartao className="grid gap-4">
        <Sobretitulo>Acompanhamento</Sobretitulo>
        {pendencias.length ? (
          <Painel
            titulo={`Minhas pendências abertas: ${pendencias.length}`}
            acoes={
              <Botao pequeno onClick={onVerPendencias} aria-label="Ver minhas pendências abertas">
                Verificar
              </Botao>
            }
          >
            <PendenciaAbertaCard pendencia={pendencias[0]} onOpen={onVerPendencias} />
          </Painel>
        ) : null}
        <Painel
          titulo={`Próximas agendas no mês: ${proximas.length}`}
          acoes={
            proximas.length ? (
              <Botao pequeno onClick={onVerProximas} aria-label="Ver próximas agendas">
                Ver todas
              </Botao>
            ) : null
          }
        >
          <div className="grid gap-2">
            {proximas.length ? null : (
              <p className="m-0 text-sm text-muted-foreground">Nenhuma visita agendada até o fim do mês.</p>
            )}
            {proximas.slice(0, 2).map((visita) => (
              <VisitaCard key={visita.id} visita={visita} comData onOpen={() => onOpen(visita)} />
            ))}
          </div>
        </Painel>
      </Cartao>
    </aside>
  );
}
