import { useState } from "react";

import { toDateInput } from "@/lib/dates";
import type { Carteira, Visita } from "@/services/agendaApi";

import { filtrarVisitas, OPCOES_STATUS_FILTRO } from "../../model/visita";
import Botao from "../Botao";
import CampoCarteira from "../campos/CampoCarteira";
import CampoMes from "../campos/CampoMes";
import CampoSelect from "../campos/CampoSelect";
import { Aviso, Painel } from "../Layout";
import VisitaCard from "../VisitaCard";
import AtaPrevia from "./AtaPrevia";

export default function AtaTab({ visitas, carteiras }: { visitas: Visita[]; carteiras: Carteira[] }) {
  const [mes, setMes] = useState(() => toDateInput().slice(0, 7));
  const [carteira, setCarteira] = useState("");
  const [status, setStatus] = useState("");
  const [visitaId, setVisitaId] = useState<number | null>(null);
  const [previa, setPrevia] = useState(false);

  const encontradas = filtrarVisitas(visitas, { carteira, status }).filter((visita) => visita.date.startsWith(mes));
  // Trocar o filtro descarta a visita que saiu da lista.
  const selecionada = encontradas.find((visita) => visita.id === visitaId);

  if (previa && selecionada) return <AtaPrevia visita={selecionada} onVoltar={() => setPrevia(false)} />;

  return (
    <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
      <Painel titulo="Filtros da ata">
        <div className="grid gap-3">
          <CampoMes rotulo="Mês" value={mes} onChange={setMes} />
          <CampoCarteira carteiras={carteiras} value={carteira} onChange={setCarteira} />
          <CampoSelect rotulo="Status" value={status} options={OPCOES_STATUS_FILTRO} onChange={setStatus} />
        </div>
      </Painel>
      <Painel titulo={`Selecione uma visita (${encontradas.length})`}>
        {encontradas.length ? null : <Aviso>Nenhuma visita encontrada para gerar ata.</Aviso>}
        <div className="max-h-[340px] grid gap-2 overflow-y-auto pr-1">
          {encontradas.map((visita) => (
            <VisitaCard
              key={visita.id}
              visita={visita}
              comData
              selecionada={visita.id === visitaId}
              onOpen={() => setVisitaId(visita.id)}
            />
          ))}
        </div>
        <Botao variante="primario" className="mt-4 w-full" disabled={!selecionada} onClick={() => setPrevia(true)}>
          Pré-visualizar ATA
        </Botao>
      </Painel>
    </div>
  );
}
