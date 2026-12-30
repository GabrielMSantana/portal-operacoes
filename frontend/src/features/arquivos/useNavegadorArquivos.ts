import { useState } from "react";

import { copyToClipboard } from "@/lib/clipboard";
import { navegarArquivos, type ItemCompartilhado } from "@/services/arquivosApi";
import { getApiError } from "@/services/httpClient";

import { obterCaminhoPai, possuiCaminhoMinimo } from "./caminhos";

export type ArquivosFeedback = { type: "success" | "danger"; message: string };
type Operacao = "" | "buscar" | "voltar" | "abrir";

/** Navegação em pastas compartilhada pelas telas de importação e exportação. */
export function useNavegadorArquivos() {
  const [caminho, setCaminho] = useState("");
  const [consultado, setConsultado] = useState("");
  const [itens, setItens] = useState<ItemCompartilhado[]>([]);
  const [operacao, setOperacao] = useState<Operacao>("");
  const [caminhoOcupado, setCaminhoOcupado] = useState("");
  const [feedback, setFeedback] = useState<ArquivosFeedback | null>(null);
  const caminhoPai = obterCaminhoPai(consultado || caminho);

  async function carregar(destino: string) {
    const data = await navegarArquivos(destino);
    setItens(data.itens);
    setConsultado(data.caminho_atual);
    setCaminho(data.caminho_atual);
    return data;
  }

  async function executar(tipo: Operacao, destino: string, mensagemErro: string) {
    setOperacao(tipo);
    setFeedback(null);
    try {
      return await carregar(destino);
    } catch (error) {
      setFeedback({ type: "danger", message: getApiError(error, mensagemErro) });
      return null;
    } finally {
      setOperacao("");
      setCaminhoOcupado("");
    }
  }

  async function buscar() {
    const data = await executar("buscar", caminho, "Falha ao consultar a pasta.");
    if (data) setFeedback({ type: "success", message: `${data.itens.length} item(ns) localizado(s).` });
  }

  async function abrir(item: ItemCompartilhado) {
    setCaminhoOcupado(item.caminho);
    await executar("abrir", item.caminho, "Falha ao abrir a pasta.");
  }

  async function voltar() {
    if (caminhoPai) await executar("voltar", caminhoPai, "Falha ao voltar para a pasta anterior.");
  }

  async function copiarCaminho(item: ItemCompartilhado) {
    setFeedback(null);
    try {
      await copyToClipboard(item.caminho);
      setFeedback({ type: "success", message: "Caminho copiado com sucesso." });
    } catch (error) {
      setFeedback({ type: "danger", message: getApiError(error, "Falha ao copiar caminho.") });
    }
  }

  return {
    caminho,
    setCaminho,
    caminhoValido: possuiCaminhoMinimo(caminho),
    consultado,
    itens,
    operacao,
    carregando: operacao !== "",
    caminhoOcupado,
    setCaminhoOcupado,
    podeVoltar: Boolean(caminhoPai),
    feedback,
    setFeedback,
    carregar,
    buscar,
    abrir,
    voltar,
    copiarCaminho,
  };
}

export type NavegadorArquivos = ReturnType<typeof useNavegadorArquivos>;
