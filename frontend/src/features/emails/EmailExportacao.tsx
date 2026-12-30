import { useState } from "react";

import ChartCard from "@/components/charts/ChartCard";
import { downloadCsv } from "@/lib/csv";
import { consultarEmailDashboard, type EmailDashboard } from "@/services/emailsApi";
import { getApiError } from "@/services/httpClient";

import { EXPORTACOES } from "./exportacoes";

type EmailExportacaoProps = {
  dashboard: EmailDashboard;
  params: URLSearchParams;
  onError: (message: string) => void;
};

export default function EmailExportacao({ dashboard, params, onError }: EmailExportacaoProps) {
  const [selecionada, setSelecionada] = useState(EXPORTACOES[0].id);
  const [exportando, setExportando] = useState(false);

  async function handleExport() {
    const exportacao = EXPORTACOES.find((item) => item.id === selecionada) ?? EXPORTACOES[0];
    setExportando(true);
    try {
      const origem = exportacao.requerDetalhes ? await consultarEmailDashboard(params, true) : dashboard;
      downloadCsv(exportacao.fileName, exportacao.header, exportacao.getRows(origem));
    } catch (error) {
      onError(getApiError(error, "Falha ao exportar os detalhes do período."));
    } finally {
      setExportando(false);
    }
  }

  return (
    <ChartCard title="Baixar dados do painel">
      <div className="chart-export-card">
        <label className="field">
          <span>Selecione o relatório</span>
          <select value={selecionada} onChange={(event) => setSelecionada(event.target.value)}>
            {EXPORTACOES.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <p>O arquivo é gerado conforme o período filtrado, com as colunas do relatório escolhido.</p>
        <button className="button button--secondary" type="button" onClick={() => void handleExport()} disabled={exportando}>
          {exportando ? "Preparando..." : "Exportar CSV"}
        </button>
      </div>
    </ChartCard>
  );
}
