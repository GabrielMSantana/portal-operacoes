import { formatBytes } from "@/lib/format";
import type { Chamado } from "@/services/chamadosApi";

import { useEvidencia } from "../hooks/useEvidencia";

/** SVG fica de fora: aberto direto no navegador, poderia executar script. */
const IMAGENS_SEGURAS = ["image/png", "image/jpeg", "image/gif", "image/webp"];

export default function EvidenciaPanel({ chamado }: { chamado: Chamado }) {
  const { url, loading } = useEvidencia(chamado.id, chamado.possui_evidencia);
  const nome = chamado.evidencia_nome || "anexo";
  const ehImagem = IMAGENS_SEGURAS.includes(chamado.evidencia_mime.toLowerCase());

  return (
    <section className="chamados-panel" aria-label="Evidência">
      <div className="section-header">
        <p className="eyebrow">Evidência</p>
        {url ? (
          <a className="button button--secondary" href={url} download={nome}>
            Baixar anexo
          </a>
        ) : null}
      </div>
      {loading ? (
        <div className="page-loader" role="status">
          Carregando evidência...
        </div>
      ) : !url ? (
        <div className="empty-state">O anexo existe, mas não foi possível exibi-lo agora.</div>
      ) : ehImagem ? (
        <img className="chamados-evidencia__imagem" src={url} alt={`Evidência do chamado: ${nome}`} />
      ) : (
        <p className="chamados-evidencia__arquivo">
          <strong>{nome}</strong>
          <span className="muted">
            {chamado.evidencia_mime || "Arquivo"} · {formatBytes(chamado.evidencia_tamanho)}
          </span>
        </p>
      )}
    </section>
  );
}
