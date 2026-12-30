import { FormEvent, useState } from "react";

import Modal from "@/components/modals/Modal";
import { useToast } from "@/contexts/ToastContext";
import { normalizeText } from "@/lib/format";
import { criarChamado, type Chamado } from "@/services/chamadosApi";
import { getApiError } from "@/services/httpClient";

import type { CatalogosState } from "../hooks/useCatalogos";
import {
  EXEMPLOS,
  EXTENSOES_EVIDENCIA,
  FORM_INICIAL,
  MAX_EVIDENCIAS,
  classificarTipo,
  montarDescricao,
  pedeComplemento,
  validarNovoChamado,
  type AreaTipo,
  type NovoChamadoForm,
} from "../model/novoChamado";
import { EscolhaField, ListaField } from "./CamposComplementares";

type NovoChamadoModalProps = {
  catalogos: CatalogosState;
  onClose: () => void;
  onCreated: (chamado: Chamado) => void;
};

function Etapas({ form }: { form: NovoChamadoForm }) {
  const etapas = [
    { label: "Tipo da área", feita: Boolean(form.areaTipo) },
    { label: "Área", feita: Boolean(form.areaId) },
    { label: "Solicitação", feita: Boolean(form.tipoId) },
  ];
  const atual = etapas.findIndex((etapa) => !etapa.feita);

  return (
    <ol className="etapas field--full" aria-label="Etapas do chamado">
      {etapas.map((etapa, index) => (
        <li
          key={etapa.label}
          className={`etapas__item${etapa.feita ? " etapas__item--feita" : ""}${index === atual ? " etapas__item--atual" : ""}`}
          aria-current={index === atual ? "step" : undefined}
        >
          {index + 1}. {etapa.label}
        </li>
      ))}
    </ol>
  );
}

export default function NovoChamadoModal({ catalogos, onClose, onCreated }: NovoChamadoModalProps) {
  const toast = useToast();
  const [form, setForm] = useState(FORM_INICIAL);
  const [saving, setSaving] = useState(false);
  const { areas, tipos, loading } = catalogos;
  const areasDoTipo = areas.filter((item) => normalizeText(item.tp_area) === form.areaTipo);
  const exemplos = EXEMPLOS[form.tipo];

  const alterar = (patch: Partial<NovoChamadoForm>) => setForm((current) => ({ ...current, ...patch }));

  function alterarTipo(tipoId: string) {
    const tipoNome = tipos.find((item) => String(item.id_tipo_solicitacao) === tipoId)?.nm_tipo_solicitacao ?? "";
    alterar({ tipoId, tipoNome, tipo: classificarTipo(tipoNome) });
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const erro = validarNovoChamado(form);
    if (erro) {
      toast.error("Informações obrigatórias", erro);
      return;
    }
    setSaving(true);
    try {
      const criado = await criarChamado({
        titulo: form.titulo,
        descricao: montarDescricao(form),
        tipo_solicitacao: form.tipo,
        prioridade: "medium",
        evidencia: form.evidencia,
      });
      toast.success("Chamado criado", `Chamado #${criado.id} registrado com sucesso.`);
      onCreated(criado);
    } catch (error) {
      toast.error("Falha ao criar", getApiError(error, "Não foi possível criar o chamado."));
      setSaving(false);
    }
  }

  return (
    <Modal open eyebrow="Novo registro" title="Novo chamado" onClose={onClose}>
      <form className="form-grid form-grid--two" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <Etapas form={form} />
        <label className="field">
          <span>Tipo da área</span>
          <select
            value={form.areaTipo}
            onChange={(event) => alterar({ areaTipo: event.target.value as AreaTipo, areaId: "", areaNome: "" })}
            disabled={loading}
          >
            <option value="">Selecione</option>
            <option value="interna">Interna</option>
            <option value="externa">Externa</option>
          </select>
        </label>
        {form.areaTipo ? (
          <label className="field">
            <span>Área</span>
            <select
              value={form.areaId}
              onChange={(event) =>
                alterar({
                  areaId: event.target.value,
                  areaNome: areasDoTipo.find((item) => String(item.id_area) === event.target.value)?.nm_area ?? "",
                })
              }
              disabled={!areasDoTipo.length}
            >
              <option value="">{areasDoTipo.length ? "Selecione" : "Nenhuma área encontrada"}</option>
              {areasDoTipo.map((area) => (
                <option key={area.id_area} value={area.id_area}>
                  {area.nm_area}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {form.areaId ? (
          <>
            <label className="field">
              <span>Tipo de solicitação</span>
              <select value={form.tipoId} onChange={(event) => alterarTipo(event.target.value)} disabled={!tipos.length}>
                <option value="">{tipos.length ? "Selecione" : "Nenhum tipo encontrado"}</option>
                {tipos.map((tipo) => (
                  <option key={tipo.id_tipo_solicitacao} value={tipo.id_tipo_solicitacao}>
                    {tipo.nm_tipo_solicitacao}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Título</span>
              <input
                value={form.titulo}
                maxLength={255}
                onChange={(event) => alterar({ titulo: event.target.value })}
                placeholder={exemplos.titulo}
              />
            </label>
            <label className="field field--full">
              <span>Descrição</span>
              <textarea
                rows={6}
                value={form.descricao}
                onChange={(event) => alterar({ descricao: event.target.value })}
                placeholder={exemplos.descricao}
              />
            </label>
            {pedeComplemento(form.tipo) ? (
              <div className="complemento field--full">
                <ListaField
                  label="Caminhos"
                  singular="caminho"
                  hint={exemplos.caminhos}
                  values={form.caminhos}
                  onChange={(caminhos) => alterar({ caminhos })}
                />
                <EscolhaField
                  name="possuiUsuarios"
                  label="Possui usuários?"
                  hint="Usuário de acesso a SFTP, site ou outro serviço envolvido."
                  value={form.possuiUsuarios}
                  onChange={(possuiUsuarios) => alterar({ possuiUsuarios })}
                />
                {form.possuiUsuarios ? (
                  <ListaField
                    label="Usuários"
                    singular="usuário"
                    values={form.usuarios}
                    onChange={(usuarios) => alterar({ usuarios })}
                  />
                ) : null}
                <EscolhaField
                  name="possuiSenha"
                  label="Possui senhas?"
                  hint="Não escreva senhas no chamado: combine o envio pelo cofre de senhas com quem for atender."
                  value={form.possuiSenha}
                  onChange={(possuiSenha) => alterar({ possuiSenha })}
                />
                <EscolhaField
                  name="possuiLinks"
                  label="Possui links?"
                  value={form.possuiLinks}
                  onChange={(possuiLinks) => alterar({ possuiLinks })}
                />
                {form.possuiLinks ? (
                  <ListaField label="Links" singular="link" values={form.links} onChange={(links) => alterar({ links })} />
                ) : null}
              </div>
            ) : null}
            <label className="field field--full">
              <span>Evidência (até {MAX_EVIDENCIAS} arquivos)</span>
              <input
                type="file"
                multiple
                accept={EXTENSOES_EVIDENCIA}
                onChange={(event) => alterar({ evidencia: Array.from(event.target.files ?? []) })}
              />
            </label>
            <div className="page-header__actions field--full">
              <button className="button" type="submit" disabled={saving}>
                {saving ? "Registrando..." : "Registrar chamado"}
              </button>
            </div>
          </>
        ) : null}
      </form>
    </Modal>
  );
}
