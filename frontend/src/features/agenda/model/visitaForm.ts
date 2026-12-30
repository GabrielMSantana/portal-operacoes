import { isRichTextEmpty, sanitizeRichText } from "@/lib/richText";
import type { Participante, Pendencia, StatusVisita, Visita, VisitaPayload } from "@/services/agendaApi";

import { horaCurta } from "./visita";

export type VisitaForm = {
  date: string;
  horarioEntrada: string;
  horarioSaida: string;
  carteira: string;
  localVisita: string;
  motivoVisita: string;
  statusVisita: StatusVisita;
  resumoVisita: string;
  oQueFoiFeito: string;
  observacoes: string;
  pendencias: Pendencia[];
  participantes: Participante[];
};

export type AbaForm = "agendamento" | "registro" | "pendencias" | "observacoes";

export function formVazio(date: string): VisitaForm {
  return {
    date,
    horarioEntrada: "08:00",
    horarioSaida: "09:00",
    carteira: "",
    localVisita: "",
    motivoVisita: "",
    statusVisita: "AGENDADA",
    resumoVisita: "",
    oQueFoiFeito: "",
    observacoes: "",
    pendencias: [],
    participantes: [],
  };
}

export function formDaVisita(visita: Visita): VisitaForm {
  return {
    date: visita.date,
    horarioEntrada: horaCurta(visita.horario_entrada) || "08:00",
    horarioSaida: horaCurta(visita.horario_saida) || "09:00",
    carteira: visita.carteira,
    localVisita: visita.local_visita ?? "",
    motivoVisita: visita.motivo_visita,
    statusVisita: visita.status_visita,
    resumoVisita: visita.resumo_visita ?? "",
    oQueFoiFeito: visita.o_que_foi_feito ?? "",
    observacoes: visita.observacoes ?? "",
    pendencias: visita.pendencias,
    participantes: visita.participantes,
  };
}

const ouNulo = (value?: string | null) => value?.trim() || null;

export function montarPayload(form: VisitaForm): VisitaPayload {
  return {
    date: form.date,
    horario_entrada: form.horarioEntrada,
    horario_saida: form.horarioSaida,
    carteira: form.carteira.trim(),
    local_visita: ouNulo(form.localVisita),
    motivo_visita: sanitizeRichText(form.motivoVisita),
    status_visita: form.statusVisita,
    resumo_visita: sanitizeRichText(form.resumoVisita),
    o_que_foi_feito: sanitizeRichText(form.oQueFoiFeito),
    observacoes: sanitizeRichText(form.observacoes),
    pendencias: form.pendencias
      .filter((item) => item.descricao.trim())
      .map((item) => ({
        id: item.id ?? null,
        descricao: item.descricao.trim(),
        responsavel: ouNulo(item.responsavel),
        observacao: ouNulo(item.observacao),
        status_pendencia: item.status_pendencia ?? "PENDENTE",
        login_resolucao: item.login_resolucao ?? null,
        data_resolucao: item.data_resolucao ?? null,
      })),
    participantes: form.participantes
      .filter((item) => item.nome.trim())
      .map((item) => ({
        tipo: item.tipo,
        nome: item.nome.trim(),
        area_cargo: ouNulo(item.area_cargo),
        observacao: ouNulo(item.observacao),
      })),
  };
}

const HORARIO = /^([01]\d|2[0-3]):[0-5]\d$/;

/** Devolve o primeiro erro e a aba em que ele está, para levar o usuário até o campo. */
export function validarForm(form: VisitaForm): { mensagem: string; aba: AbaForm } | null {
  const erro = (mensagem: string, aba: AbaForm = "agendamento") => ({ mensagem, aba });
  if (!form.date) return erro("Informe a data da visita.");
  if (!HORARIO.test(form.horarioEntrada) || !HORARIO.test(form.horarioSaida)) {
    return erro("Informe os horários no formato HH:MM.");
  }
  if (form.horarioSaida <= form.horarioEntrada) return erro("O horário de saída precisa ser depois da entrada.");
  if (!form.carteira.trim()) return erro("Informe a carteira.");
  if (isRichTextEmpty(form.motivoVisita)) return erro("Informe o motivo da visita.");
  if (form.pendencias.some((item) => !item.descricao.trim() && (item.id || item.responsavel || item.observacao))) {
    return erro("Descreva a pendência ou remova o item vazio.", "pendencias");
  }
  if (form.participantes.some((item) => !item.nome.trim() && (item.area_cargo || item.observacao))) {
    return erro("Informe o nome do participante ou remova o item vazio.", "registro");
  }
  return null;
}

/** Linhas adicionadas e deixadas em branco também contam como iguais. */
export function formAlterado(inicial: VisitaForm, atual: VisitaForm) {
  const incompletos = atual.pendencias.some((item) => !item.descricao.trim() && (item.responsavel || item.observacao));
  return incompletos || JSON.stringify(montarPayload(inicial)) !== JSON.stringify(montarPayload(atual));
}
