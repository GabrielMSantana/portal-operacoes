import { useState } from "react";

import type { Carteira, Visita } from "@/services/agendaApi";

import Abas from "../Abas";
import Botao from "../Botao";
import Dialogo from "../Dialogo";
import AtaTab from "./AtaTab";
import RelatorioTab from "./RelatorioTab";

const ABAS = [
  { id: "ata", label: "Ata" },
  { id: "relatorio", label: "Relatório" },
] as const;

type ExportarDialogoProps = { visitas: Visita[]; carteiras: Carteira[]; onClose: () => void };

export default function ExportarDialogo({ visitas, carteiras, onClose }: ExportarDialogoProps) {
  const [aba, setAba] = useState<(typeof ABAS)[number]["id"]>("ata");

  return (
    <Dialogo
      sobretitulo="Exportar visitas"
      titulo="Ata ou relatório"
      descricao="Gere a ata de uma visita específica ou exporte um relatório por período."
      largura="g"
      onClose={onClose}
      acoes={<Botao onClick={onClose}>Fechar</Botao>}
    >
      <Abas rotulo="Tipo de documento" abas={ABAS} ativa={aba} onChange={setAba} />
      {aba === "ata" ? (
        <AtaTab visitas={visitas} carteiras={carteiras} />
      ) : (
        <RelatorioTab visitas={visitas} carteiras={carteiras} />
      )}
    </Dialogo>
  );
}
