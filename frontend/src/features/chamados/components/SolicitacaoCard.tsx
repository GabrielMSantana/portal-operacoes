import { FormEvent, useState } from "react";

import Modal from "@/components/modals/Modal";
import type { Chamado } from "@/services/chamadosApi";

import type { AcoesChamado } from "../hooks/useAcoesChamado";
import { agruparComplementares, descreverTipoSolicitacao } from "../model/apresentacao";
import { parseSolicitacao } from "../model/descricao";

type SolicitacaoCardProps = {
  chamado: Chamado;
  acoes: AcoesChamado;
  /** O solicitante pode corrigir ou excluir enquanto ninguém iniciou o atendimento. */
  editavel: boolean;
};

export default function SolicitacaoCard({ chamado, acoes, editavel }: SolicitacaoCardProps) {
  const solicitacao = parseSolicitacao(chamado.descricao);
  const grupos = agruparComplementares(solicitacao);
  const tipo = descreverTipoSolicitacao(solicitacao);
  const [rascunho, setRascunho] = useState<string | null>(null);
  const [confirmandoExclusao, setConfirmandoExclusao] = useState(false);
  const excluindo = acoes.acao === "excluir";
  const editando = editavel && rascunho !== null;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (rascunho?.trim() && (await acoes.salvarResumo(rascunho))) setRascunho(null);
  }

  return (
    <section className="chamados-panel" aria-label="Solicitação">
      <div className="section-header">
        <p className="eyebrow">Solicitação{tipo ? ` - ${tipo}` : ""}</p>
        {editavel && !editando ? (
          <div className="page-header__actions">
            <button
              className="button button--secondary"
              type="button"
              onClick={() => setRascunho(solicitacao.textoPrincipal)}
            >
              Editar chamado
            </button>
            <button className="button button--danger" type="button" onClick={() => setConfirmandoExclusao(true)}>
              Excluir chamado
            </button>
          </div>
        ) : null}
      </div>

      {editando ? (
        <form className="stack-md" onSubmit={(event) => void handleSubmit(event)}>
          <label className="field">
            <span>Solicitação enviada</span>
            <textarea rows={8} value={rascunho} onChange={(event) => setRascunho(event.target.value)} required />
          </label>
          <div className="page-header__actions">
            <button className="button button--ghost-neutral" type="button" onClick={() => setRascunho(null)}>
              Cancelar
            </button>
            <button className="button" type="submit" disabled={acoes.acao === "resumo" || !rascunho.trim()}>
              {acoes.acao === "resumo" ? "Salvando..." : "Salvar alteração"}
            </button>
          </div>
        </form>
      ) : (
        <p className="chamados-descricao">{solicitacao.textoPrincipal || "-"}</p>
      )}

      {grupos.length ? (
        <dl className="chamados-complementares">
          {grupos.map((grupo) => (
            <div key={grupo.label}>
              <dt>{grupo.label}</dt>
              {grupo.items.map((item) => (
                <dd key={item}>{item}</dd>
              ))}
            </div>
          ))}
        </dl>
      ) : null}

      <Modal
        open={confirmandoExclusao}
        className="modal--confirmacao"
        eyebrow="Exclusão"
        title={`Excluir o chamado #${chamado.id}?`}
        description={`"${chamado.titulo}" e a evidência serão removidos. Não dá para desfazer.`}
        onClose={() => setConfirmandoExclusao(false)}
      >
        <div className="page-header__actions">
          <button className="button button--ghost-neutral" type="button" onClick={() => setConfirmandoExclusao(false)}>
            Cancelar
          </button>
          <button
            className="button button--danger"
            type="button"
            disabled={excluindo}
            onClick={() => void acoes.excluir().finally(() => setConfirmandoExclusao(false))}
          >
            {excluindo ? "Excluindo..." : "Confirmar exclusão"}
          </button>
        </div>
      </Modal>
    </section>
  );
}
