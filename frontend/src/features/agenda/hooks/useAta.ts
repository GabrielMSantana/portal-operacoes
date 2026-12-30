import { useRef, useState } from "react";

import { downloadBlob } from "@/lib/download";
import { enviarAta, gerarAtaPdf, type Visita } from "@/services/agendaApi";
import { getApiError } from "@/services/httpClient";

import { juntarAnexos } from "../model/anexos";
import { codigoAta, geradoEm, montarDocumento } from "../model/documento";

/** Gera o PDF da ata a partir da prévia e a envia por e-mail. */
export function useAta(visita: Visita) {
  const documentoRef = useRef<HTMLElement | null>(null);
  const pdfRef = useRef<Blob | null>(null);
  const [ocupado, setOcupado] = useState<"" | "baixando" | "enviando">("");
  const [mensagem, setMensagem] = useState("");
  const [anexos, setAnexos] = useState<File[]>([]);

  const montarHtml = () =>
    montarDocumento({ titulo: codigoAta(visita.id), corpo: documentoRef.current?.outerHTML ?? "" });

  async function obterPdf() {
    pdfRef.current ??= await gerarAtaPdf(visita.id, montarHtml());
    return pdfRef.current;
  }

  async function executar(estado: "baixando" | "enviando", acao: () => Promise<string>, erro: string) {
    setOcupado(estado);
    setMensagem("");
    try {
      setMensagem(await acao());
    } catch (error) {
      setMensagem(getApiError(error, erro));
    } finally {
      setOcupado("");
    }
  }

  const baixar = () =>
    executar(
      "baixando",
      async () => {
        downloadBlob(await obterPdf(), `ata-reuniao-${visita.id}.pdf`);
        return "PDF baixado com sucesso.";
      },
      "Não foi possível gerar o PDF da ATA.",
    );

  const enviar = (destinatarios: string[]) =>
    executar(
      "enviando",
      async () => {
        // Sem o PDF pronto, o servidor o gera a partir do HTML.
        const pdf = await obterPdf().catch(() => null);
        const resposta = await enviarAta(visita.id, { html: montarHtml(), pdf, destinatarios, anexos });
        setAnexos([]);
        return `ATA enviada para ${resposta.destino || "a lista padrão"} em ${resposta.enviado_em_formatado || geradoEm()}.`;
      },
      "Não foi possível enviar a ATA por e-mail.",
    );

  function adicionarAnexos(files: File[]) {
    const resultado = juntarAnexos(anexos, files);
    setAnexos(resultado.anexos);
    setMensagem(resultado.aviso);
  }

  return {
    documentoRef,
    ocupado,
    mensagem,
    anexos,
    adicionarAnexos,
    removerAnexo: (index: number) => setAnexos(anexos.filter((_, position) => position !== index)),
    baixar,
    enviar,
  };
}
