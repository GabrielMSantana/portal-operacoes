import { FormEvent } from "react";

import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { formatShortDateTime } from "@/lib/dates";
import type { ChamadoPrioridade } from "@/services/chamadosApi";

import type { AcoesChamado } from "../hooks/useAcoesChamado";
import type { AtendimentoFormState } from "../hooks/useAtendimentoForm";
import type { CatalogosState } from "../hooks/useCatalogos";
import { useResponsaveis } from "../hooks/useResponsaveis";
import {
  ETAPAS,
  PRIORIDADES,
  exibePrioridade,
  exigeDataPrevista,
  exigeImpedimento,
  validarAtendimento,
  type EtapaAtendimento,
} from "../model/atendimento";
import PlataformaCombobox, { plataformaCadastrada } from "./PlataformaCombobox";

type AtendimentoPanelProps = {
  state: AtendimentoFormState;
  acoes: AcoesChamado;
  catalogos: CatalogosState;
};

export default function AtendimentoPanel({ state, acoes, catalogos }: AtendimentoPanelProps) {
  const { user } = useAuth();
  const toast = useToast();
  const responsaveis = useResponsaveis();
  const { form, historico, indiceEditado, alterar, alterarEtapa, editarRegistro, reiniciar } = state;
  const editando = indiceEditado !== null;
  const salvando = acoes.acao === "atendimento";
  const responsavelForaDaLista =
    form.responsavelLogin && !responsaveis.some((item) => item.nm_login === form.responsavelLogin);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const erro = validarAtendimento(form, plataformaCadastrada(catalogos.plataformas, form.plataforma));
    if (erro) {
      toast.error("Revise o atendimento", erro);
      return;
    }
    const atualizado = await acoes.salvarAtendimento(form, indiceEditado);
    if (atualizado) reiniciar(atualizado);
  }

  return (
    <aside aria-label="Controle do atendimento">
      <form className="chamados-panel" onSubmit={(event) => void handleSubmit(event)}>
        <p className="eyebrow">Controle</p>
        {historico.length ? (
          <label className="field">
            <span>Editar andamento</span>
            <select
              value={indiceEditado ?? ""}
              onChange={(event) => editarRegistro(event.target.value === "" ? null : Number(event.target.value))}
            >
              <option value="">Novo registro</option>
              {historico
                .map((registro, index) => (
                  <option key={index} value={index}>
                    {ETAPAS[registro.etapa].label} - {formatShortDateTime(registro.data)}
                  </option>
                ))
                .reverse()}
            </select>
          </label>
        ) : null}
        <label className="field">
          <span>Status</span>
          <select value={form.etapa} onChange={(event) => alterarEtapa(event.target.value as EtapaAtendimento)}>
            {Object.entries(ETAPAS).map(([etapa, { label }]) => (
              <option key={etapa} value={etapa}>
                {label}
              </option>
            ))}
          </select>
        </label>
        {exibePrioridade(form.etapa) ? (
          <label className="field">
            <span>Prioridade</span>
            <select
              value={form.prioridade}
              onChange={(event) => alterar({ prioridade: event.target.value as ChamadoPrioridade })}
            >
              {Object.entries(PRIORIDADES).map(([prioridade, { label }]) => (
                <option key={prioridade} value={prioridade}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {exigeDataPrevista(form.etapa) ? (
          <label className="field">
            <span>Data prevista de finalização</span>
            <input
              type="date"
              value={form.dataPrevista}
              onChange={(event) => alterar({ dataPrevista: event.target.value })}
            />
          </label>
        ) : null}
        <label className="field">
          <span>Responsável</span>
          <select
            value={form.responsavelLogin}
            onChange={(event) => {
              const login = event.target.value;
              const nome = responsaveis.find((item) => item.nm_login === login)?.nm_colaborador ?? "";
              alterar({ responsavelLogin: login, responsavelNome: nome });
            }}
          >
            <option value="">Não atribuído</option>
            {responsavelForaDaLista ? (
              <option value={form.responsavelLogin}>{form.responsavelNome || form.responsavelLogin}</option>
            ) : null}
            {responsaveis.map((item) => (
              <option key={item.id_usuario} value={item.nm_login}>
                {item.nm_colaborador}
              </option>
            ))}
          </select>
        </label>
        <button
          className="button button--secondary"
          type="button"
          onClick={() =>
            alterar({
              responsavelLogin: user?.nm_login ?? "",
              responsavelNome: user?.nm_colaborador || user?.nm_login || "",
            })
          }
        >
          Pegar para mim
        </button>
        <PlataformaCombobox
          value={form.plataforma}
          plataformas={catalogos.plataformas}
          onChange={(plataforma) => alterar({ plataforma })}
          onCreate={catalogos.adicionarPlataforma}
        />
        <label className="field">
          <span>Passo atual (opcional)</span>
          <textarea
            rows={4}
            value={form.passoAtual}
            onChange={(event) => alterar({ passoAtual: event.target.value })}
            placeholder="Descreva em que etapa o atendimento está agora."
          />
        </label>
        {exigeImpedimento(form.etapa) ? (
          <label className="field">
            <span>Impedimento</span>
            <textarea
              rows={4}
              value={form.impedimento}
              onChange={(event) => alterar({ impedimento: event.target.value })}
              placeholder={
                form.etapa === "pausado"
                  ? "Registre o motivo da pausa para o atendimento."
                  : "Informe quais dados ou retornos ainda estão pendentes para continuar."
              }
            />
          </label>
        ) : null}
        <div className="page-header__actions">
          {editando ? (
            <button className="button button--ghost-neutral" type="button" onClick={() => editarRegistro(null)}>
              Novo andamento
            </button>
          ) : null}
          <button className="button" type="submit" disabled={salvando}>
            {salvando ? "Salvando..." : editando ? "Salvar edição" : "Salvar atualização"}
          </button>
        </div>
      </form>
    </aside>
  );
}
