import { FormEvent, useRef, useState } from "react";

import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import PageHeader from "@/components/ui/PageHeader";
import { enviarArquivos } from "@/services/arquivosApi";
import { getApiError } from "@/services/httpClient";

import CaminhoForm from "./CaminhoForm";
import ItensTable from "./ItensTable";
import { useNavegadorArquivos } from "./useNavegadorArquivos";

export default function ArquivosImportacaoPage() {
  const navegador = useNavegadorArquivos();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);

  async function handleUpload(event: FormEvent) {
    event.preventDefault();
    setUploading(true);
    navegador.setFeedback(null);
    try {
      const data = await enviarArquivos(files, navegador.caminho);
      setFiles([]);
      if (inputRef.current) inputRef.current.value = "";
      navegador.setFeedback({ type: "success", message: data.mensagem });
      await navegador.carregar(data.caminho_destino || navegador.caminho);
    } catch (error) {
      navegador.setFeedback({ type: "danger", message: getApiError(error, "Falha ao importar arquivos.") });
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="stack-lg">
      <FeedbackToastBridge feedback={navegador.feedback} successTitle="Operação concluída" errorTitle="Falha na importação" />
      <PageHeader
        eyebrow="Arquivos"
        title="Importação"
        description="Informe o caminho de destino. Se apontar para uma pasta, os arquivos são enviados com o nome original. Se apontar para um arquivo, envie apenas um item e o nome informado será respeitado."
      />

      <section className="surface-card">
        <div className="section-header">
          <div>
            <p className="eyebrow">Upload</p>
            <h2>Enviar arquivos para um caminho específico</h2>
          </div>
        </div>
        <CaminhoForm navegador={navegador} label="Caminho completo de destino" />
        <form className="inline-form inline-form--file" onSubmit={(event) => void handleUpload(event)}>
          <label className="field field--grow">
            <span>Selecionar arquivos</span>
            <input
              ref={inputRef}
              type="file"
              multiple
              onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
            />
          </label>
          <button className="button" type="submit" disabled={uploading || !files.length || !navegador.caminhoValido}>
            {uploading ? "Enviando..." : "Importar arquivos"}
          </button>
        </form>
        <p className="muted">O portal só acessa os servidores liberados na configuração do backend.</p>
      </section>

      <ItensTable navegador={navegador} title="Conteúdo do destino" exportFileName="conteudo-importacao.csv" />
    </div>
  );
}
