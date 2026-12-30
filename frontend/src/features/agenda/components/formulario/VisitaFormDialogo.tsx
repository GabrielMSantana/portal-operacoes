import { FormEvent, useState } from "react";

import type { Carteira, StatusVisita, VisitaPayload } from "@/services/agendaApi";

import { OPCOES_STATUS } from "../../model/visita";
import { formAlterado, montarPayload, validarForm, type AbaForm, type VisitaForm } from "../../model/visitaForm";
import Abas from "../Abas";
import Botao from "../Botao";
import CampoCarteira from "../campos/CampoCarteira";
import CampoData from "../campos/CampoData";
import CampoHora from "../campos/CampoHora";
import CampoSelect from "../campos/CampoSelect";
import CampoTexto from "../campos/CampoTexto";
import EditorTexto from "../campos/EditorTexto";
import ConfirmacaoDialogo from "../ConfirmacaoDialogo";
import Dialogo from "../Dialogo";
import { Aviso, Painel } from "../Layout";
import ListaParticipantes from "./ListaParticipantes";
import ListaPendencias from "./ListaPendencias";

const ABAS: Array<{ id: AbaForm; label: string }> = [
  { id: "agendamento", label: "Agendamento" },
  { id: "registro", label: "Registro" },
  { id: "pendencias", label: "Pendências" },
  { id: "observacoes", label: "Observações" },
];

type VisitaFormDialogoProps = {
  inicial: VisitaForm;
  editando: boolean;
  carteiras: Carteira[];
  onSalvar: (payload: VisitaPayload) => Promise<boolean>;
  onClose: () => void;
};

export default function VisitaFormDialogo({ inicial, editando, carteiras, onSalvar, onClose }: VisitaFormDialogoProps) {
  const [form, setForm] = useState(inicial);
  const [aba, setAba] = useState<AbaForm>("agendamento");
  const [erro, setErro] = useState("");
  const [salvando, setSalvando] = useState(false);
  const [confirmandoDescarte, setConfirmandoDescarte] = useState(false);

  function alterar<K extends keyof VisitaForm>(campo: K) {
    return (valor: VisitaForm[K]) => {
      setErro("");
      setForm((current) => ({ ...current, [campo]: valor }));
    };
  }

  function fechar() {
    if (formAlterado(inicial, form)) setConfirmandoDescarte(true);
    else onClose();
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const invalido = validarForm(form);
    setErro(invalido?.mensagem ?? "");
    if (invalido) {
      setAba(invalido.aba);
      return;
    }
    setSalvando(true);
    if (!(await onSalvar(montarPayload(form)))) setSalvando(false);
  }

  return (
    <Dialogo
      sobretitulo="Cadastro"
      titulo={editando ? "Editar visita" : "Nova visita"}
      largura="g"
      onClose={fechar}
      acoes={<Botao onClick={fechar}>Fechar</Botao>}
    >
      <form className="grid gap-4" onSubmit={(event) => void handleSubmit(event)} noValidate>
        <Abas rotulo="Etapas do cadastro" abas={ABAS} ativa={aba} onChange={setAba} />

        {/* A altura mínima evita que as abas mudem de lugar a cada troca. */}
        <div className="grid content-start gap-4 sm:min-h-[440px]">
          {aba === "agendamento" ? (
            <Painel>
              <div className="grid gap-3 sm:grid-cols-3">
                <CampoData rotulo="Data" value={form.date} onChange={alterar("date")} />
                <CampoHora rotulo="Horário de entrada" value={form.horarioEntrada} onChange={alterar("horarioEntrada")} />
                <CampoHora rotulo="Horário de saída" value={form.horarioSaida} onChange={alterar("horarioSaida")} />
              </div>
              <div className="mt-3 grid gap-3">
                <CampoCarteira
                  carteiras={carteiras}
                  value={form.carteira}
                  placeholder="Selecione ou digite a carteira"
                  required
                  onChange={alterar("carteira")}
                />
                <CampoTexto
                  rotulo="Formato / Local"
                  value={form.localVisita}
                  placeholder="Ex.: Presencial, Online, Comitê"
                  onChange={alterar("localVisita")}
                />
                <EditorTexto
                  rotulo="Motivo da visita"
                  value={form.motivoVisita}
                  placeholder="Motivo da visita"
                  required
                  onChange={alterar("motivoVisita")}
                />
              </div>
            </Painel>
          ) : null}

          {aba === "registro" ? (
            <>
              <Painel>
                <div className="grid gap-3">
                  <CampoSelect
                    rotulo="Status"
                    value={form.statusVisita}
                    options={OPCOES_STATUS}
                    onChange={(status) => alterar("statusVisita")(status as StatusVisita)}
                  />
                  <EditorTexto
                    rotulo="Resumo da visita"
                    value={form.resumoVisita}
                    placeholder="Resumo geral do que aconteceu na visita."
                    onChange={alterar("resumoVisita")}
                  />
                  <EditorTexto
                    rotulo="O que foi feito"
                    value={form.oQueFoiFeito}
                    placeholder="Ações realizadas, alinhamentos ou pontos resolvidos."
                    onChange={alterar("oQueFoiFeito")}
                  />
                </div>
              </Painel>
              <ListaParticipantes itens={form.participantes} onChange={alterar("participantes")} />
            </>
          ) : null}

          {aba === "pendencias" ? <ListaPendencias itens={form.pendencias} onChange={alterar("pendencias")} /> : null}

          {aba === "observacoes" ? (
            <Painel>
              <EditorTexto
                rotulo="Observações da visita"
                value={form.observacoes}
                placeholder="Detalhes adicionais da visita."
                onChange={alterar("observacoes")}
              />
            </Painel>
          ) : null}
        </div>

        {erro ? <Aviso erro>{erro}</Aviso> : null}
        <Botao type="submit" variante="primario" className="w-full" disabled={salvando}>
          {salvando ? "Salvando..." : editando ? "Salvar alterações" : "Adicionar"}
        </Botao>
      </form>

      {confirmandoDescarte ? (
        <ConfirmacaoDialogo
          sobretitulo="Alterações não salvas"
          titulo="Descartar registro?"
          confirmar="Descartar"
          cancelar="Continuar editando"
          onConfirm={onClose}
          onClose={() => setConfirmandoDescarte(false)}
        >
          Existem informações preenchidas que ainda não foram salvas. Se fechar agora, elas serão perdidas.
        </ConfirmacaoDialogo>
      ) : null}
    </Dialogo>
  );
}
