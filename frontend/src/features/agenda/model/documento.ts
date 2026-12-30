import { APP_NAME } from "@/lib/navigation";
import { formatDateTime } from "@/lib/dates";
import { escapeHtml } from "@/lib/richText";

import documentoCss from "../documento.css?inline";

export const codigoAta = (visitaId: number) => `ATA-${String(visitaId).padStart(5, "0")}`;
export const geradoEm = () => formatDateTime(new Date().toISOString());
export const rodapeDocumento = () => `Documento gerado pelo ${APP_NAME} em ${geradoEm()}.`;

/** Página autônoma, com o CSS embutido: o backend a transforma em PDF sem acessar a rede. */
export function montarDocumento({ titulo, corpo, paisagem = false }: { titulo: string; corpo: string; paisagem?: boolean }) {
  return `<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8" />
    <title>${escapeHtml(titulo)}</title>
    <style>
      @page { size: A4${paisagem ? " landscape" : ""}; margin: 12mm; }
      html, body { margin: 0; background: #fff; }
      ${documentoCss}
      .documento { width: 100%; max-width: none; padding: 0; box-shadow: none; }
    </style>
  </head>
  <body>${corpo}</body>
</html>`;
}
