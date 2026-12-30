import { endOfMonth, startOfMonth } from "date-fns";
import { useState } from "react";

import { toDateInput } from "@/lib/dates";
import { downloadBlob } from "@/lib/download";
import { gerarRelatorioPdf, type Carteira, type Visita } from "@/services/agendaApi";
import { getApiError } from "@/services/httpClient";

import { validarPeriodo } from "../../model/relatorio";
import { montarRelatorioHtml } from "../../model/relatorioHtml";
import { filtrarVisitas, OPCOES_STATUS_FILTRO } from "../../model/visita";
import Botao from "../Botao";
import CampoCarteira from "../campos/CampoCarteira";
import CampoData from "../campos/CampoData";
import CampoSelect from "../campos/CampoSelect";
import { Aviso, Painel } from "../Layout";

export default function RelatorioTab({ visitas, carteiras }: { visitas: Visita[]; carteiras: Carteira[] }) {
  const [filtros, setFiltros] = useState(() => ({
    inicio: toDateInput(startOfMonth(new Date())),
    fim: toDateInput(endOfMonth(new Date())),
    carteira: "",
    status: "",
  }));
  const [mensagem, setMensagem] = useState("");
  const [gerando, setGerando] = useState(false);
  const alterar = (campo: keyof typeof filtros) => (valor: string) => setFiltros({ ...filtros, [campo]: valor });

  async function exportar() {
    const encontradas = filtrarVisitas(visitas, filtros);
    const erro =
      validarPeriodo(filtros) || (encontradas.length ? "" : "Nenhuma visita encontrada para os filtros selecionados.");
    setMensagem(erro);
    if (erro) return;

    setGerando(true);
    try {
      const pdf = await gerarRelatorioPdf(montarRelatorioHtml(encontradas, filtros));
      downloadBlob(pdf, `relatorio-visitas-${filtros.inicio}-a-${filtros.fim}.pdf`);
      setMensagem("Relatório baixado com sucesso.");
    } catch (error) {
      setMensagem(getApiError(error, "Não foi possível gerar o relatório em PDF."));
    } finally {
      setGerando(false);
    }
  }

  return (
    <Painel titulo="Filtros do relatório">
      <div className="grid gap-3 sm:grid-cols-2">
        <CampoData rotulo="Data inicial" value={filtros.inicio} onChange={alterar("inicio")} />
        <CampoData rotulo="Data final" value={filtros.fim} onChange={alterar("fim")} />
        <CampoCarteira carteiras={carteiras} value={filtros.carteira} onChange={alterar("carteira")} />
        <CampoSelect rotulo="Status" value={filtros.status} options={OPCOES_STATUS_FILTRO} onChange={alterar("status")} />
      </div>
      <Botao variante="primario" className="my-4 w-full" disabled={gerando} onClick={() => void exportar()}>
        {gerando ? "Gerando PDF..." : "Baixar PDF"}
      </Botao>
      {mensagem ? <Aviso>{mensagem}</Aviso> : null}
    </Painel>
  );
}
