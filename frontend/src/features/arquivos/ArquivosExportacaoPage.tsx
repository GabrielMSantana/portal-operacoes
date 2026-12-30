import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import PageHeader from "@/components/ui/PageHeader";
import { downloadBlob } from "@/lib/download";
import { baixarArquivo, type ItemCompartilhado } from "@/services/arquivosApi";
import { getApiError } from "@/services/httpClient";

import CaminhoForm from "./CaminhoForm";
import ItensTable from "./ItensTable";
import { useNavegadorArquivos } from "./useNavegadorArquivos";

export default function ArquivosExportacaoPage() {
  const navegador = useNavegadorArquivos();

  async function handleDownload(item: ItemCompartilhado) {
    navegador.setCaminhoOcupado(item.caminho);
    navegador.setFeedback(null);
    try {
      downloadBlob(await baixarArquivo(item.caminho), item.nome);
    } catch (error) {
      navegador.setFeedback({ type: "danger", message: getApiError(error, "Falha ao baixar arquivo.") });
    } finally {
      navegador.setCaminhoOcupado("");
    }
  }

  return (
    <div className="stack-lg">
      <FeedbackToastBridge feedback={navegador.feedback} successTitle="Consulta concluída" errorTitle="Falha em arquivos" />
      <PageHeader
        eyebrow="Arquivos"
        title="Exportação"
        description="Consulte por caminho de pasta para navegar e localizar arquivos, ou informe o caminho de um arquivo para baixar somente aquele item."
      />

      <section className="surface-card">
        <div className="section-header">
          <div>
            <p className="eyebrow">Consulta</p>
            <h2>Buscar arquivos por caminho</h2>
          </div>
        </div>
        <CaminhoForm navegador={navegador} label="Caminho completo da pasta ou arquivo" />
        <p className="muted">O portal só acessa os servidores liberados na configuração do backend.</p>
      </section>

      <ItensTable
        navegador={navegador}
        title="Arquivos disponíveis"
        exportFileName="arquivos-exportacao.csv"
        renderAcaoArquivo={(item) => (
          <button
            className="button"
            type="button"
            disabled={navegador.caminhoOcupado === item.caminho}
            aria-label={`Baixar ${item.nome}`}
            onClick={() => void handleDownload(item)}
          >
            {navegador.caminhoOcupado === item.caminho ? "Baixando..." : "Baixar"}
          </button>
        )}
      />
    </div>
  );
}
