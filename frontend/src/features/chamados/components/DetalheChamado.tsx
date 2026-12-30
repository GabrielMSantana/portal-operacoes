import Modal from "@/components/modals/Modal";
import { formatDateTime } from "@/lib/dates";
import type { Chamado } from "@/services/chamadosApi";

import { useAcoesChamado } from "../hooks/useAcoesChamado";
import { useAtendimentoForm } from "../hooks/useAtendimentoForm";
import type { CatalogosState } from "../hooks/useCatalogos";
import type { Visao } from "../hooks/useChamados";
import { etapaDoChamado, parseControle } from "../model/descricao";
import AndamentoTimeline from "./AndamentoTimeline";
import AtendimentoPanel from "./AtendimentoPanel";
import EvidenciaPanel from "./EvidenciaPanel";
import RetornoForm from "./RetornoForm";
import { SeloEtapa, SeloPrioridade } from "./Selos";
import SolicitacaoCard from "./SolicitacaoCard";

type DetalheChamadoProps = {
  chamado: Chamado;
  visao: Visao;
  catalogos: CatalogosState;
  onClose: () => void;
  onUpdated: (chamado: Chamado) => void;
  onDeleted: (chamadoId: number) => void;
};

export default function DetalheChamado({ chamado, visao, catalogos, onClose, onUpdated, onDeleted }: DetalheChamadoProps) {
  const acoes = useAcoesChamado(chamado, onUpdated, onDeleted);
  const formState = useAtendimentoForm(chamado);
  const { responsavelNome, plataforma } = parseControle(chamado.descricao);
  const atendimento = visao === "atendimento";

  return (
    <Modal
      open
      className="modal--wide"
      eyebrow={`Chamado #${chamado.id}`}
      title={chamado.titulo}
      onClose={onClose}
      meta={
        <p className="chamados-detalhe__meta">
          <span>Solicitante: {chamado.solicitante}</span>
          <span>Setor: {chamado.setor_solicitante || "Não informado"}</span>
          <span>Responsável: {responsavelNome || "Não atribuído"}</span>
          {atendimento ? <span>Plataforma: {plataforma || "Não definida"}</span> : null}
          <span>Solicitado em: {formatDateTime(chamado.criado_em)}</span>
        </p>
      }
      badges={
        <>
          {atendimento ? <SeloPrioridade chamado={chamado} /> : null}
          <SeloEtapa chamado={chamado} />
        </>
      }
    >
      <div className={`chamados-detalhe${atendimento ? " chamados-detalhe--atendimento" : ""}`}>
        <div className="stack-md">
          <SolicitacaoCard chamado={chamado} acoes={acoes} editavel={!atendimento && etapaDoChamado(chamado) === "aberto"} />
          <AndamentoTimeline
            chamado={chamado}
            onEditar={atendimento ? formState.editarRegistro : undefined}
          />
          {!atendimento && etapaDoChamado(chamado) === "aguardando_informacoes" ? <RetornoForm acoes={acoes} /> : null}
          {chamado.possui_evidencia ? <EvidenciaPanel chamado={chamado} /> : null}
        </div>
        {atendimento ? <AtendimentoPanel state={formState} acoes={acoes} catalogos={catalogos} /> : null}
      </div>
    </Modal>
  );
}
