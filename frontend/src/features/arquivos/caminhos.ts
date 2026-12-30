/** Caminhos compartilhados seguem o formato //servidor/pasta/arquivo. */
export function normalizarCaminho(caminho: string) {
  return caminho.trim().replace(/\\/g, "/");
}

function extrairPartes(caminho: string) {
  const valor = normalizarCaminho(caminho);
  return valor.startsWith("//") ? valor.slice(2).split("/").filter(Boolean) : [];
}

export function possuiCaminhoMinimo(caminho: string) {
  return extrairPartes(caminho).length >= 1;
}

export function obterCaminhoPai(caminho: string) {
  const partes = extrairPartes(caminho);
  return partes.length > 1 ? `//${partes.slice(0, -1).join("/")}` : "";
}
