import { httpClient } from "./httpClient";

export type ItemCompartilhado = {
  nome: string;
  caminho: string;
  tipo: "pasta" | "arquivo";
  data_modificacao?: string | null;
  tamanho_bytes?: number | null;
};

export async function navegarArquivos(caminho: string) {
  const { data } = await httpClient.get<{ status: string; caminho_atual: string; itens: ItemCompartilhado[] }>(
    "/arquivos/navegar",
    { params: { caminho } },
  );
  return data;
}

export async function enviarArquivos(files: File[], pastaDestino: string) {
  const formData = new FormData();
  files.forEach((file) => formData.append("arquivos", file));
  formData.append("pasta_destino", pastaDestino);
  const { data } = await httpClient.post<{ status: string; mensagem: string; caminho_destino: string }>(
    "/arquivos/upload",
    formData,
  );
  return data;
}

export async function baixarArquivo(caminhoArquivo: string) {
  const { data } = await httpClient.get<Blob>("/arquivos/download", {
    params: { caminho_arquivo: caminhoArquivo },
    responseType: "blob",
  });
  return data;
}
