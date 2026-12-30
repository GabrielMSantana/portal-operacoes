import { useState } from "react";

import { formatDate, formatDateTime } from "@/lib/dates";
import type { Participante, Pendencia, Visita } from "@/services/agendaApi";

import { horaCurta, isPendenciaAberta, participantesDe, pendenciasAbertas, rotuloUsuario } from "../model/visita";
import Botao from "./Botao";
import Dialogo from "./Dialogo";
import { Dado, Painel } from "./Layout";
import RichTextContent from "./RichTextContent";
import { SeloPendencia, SeloStatus } from "./Selos";

type DetalheVisitaProps = {
  visita: Visita;
  onEditar: () => void;
  onExcluir: () => void;
  onResolver: (pendenciaId: number) => Promise<unknown>;
  onVoltar?: () => void;
  onClose: () => void;
};

function PendenciaItem({ pendencia, onResolver }: { pendencia: Pendencia; onResolver: DetalheVisitaProps["onResolver"] }) {
  const [salvando, setSalvando] = useState(false);
  const aberta = isPendenciaAberta(pendencia);
  const { id } = pendencia;

  async function resolver(pendenciaId: number) {
    setSalvando(true);
    await onResolver(pendenciaId);
    setSalvando(false);
  }

  return (
    <li className="rounded-lg border border-border bg-card/60 p-3 text-sm">
      <div className="flex items-start justify-between gap-3">
        <p className="m-0 whitespace-pre-wrap font-semibold">{pendencia.descricao}</p>
        <SeloPendencia aberta={aberta}>{aberta ? "Pendente" : "Resolvida"}</SeloPendencia>
      </div>
      {pendencia.responsavel ? (
        <p className="m-0 mt-2 text-xs text-muted-foreground">Responsável: {pendencia.responsavel}</p>
      ) : null}
      {pendencia.observacao ? (
        <p className="m-0 mt-2 whitespace-pre-wrap text-xs text-muted-foreground">{pendencia.observacao}</p>
      ) : null}
      {!aberta ? (
        <p className="m-0 mt-2 text-xs text-emerald-300">
          Resolvida por {pendencia.login_resolucao || "-"}
          {pendencia.data_resolucao ? ` em ${formatDateTime(pendencia.data_resolucao)}` : ""}.
        </p>
      ) : id ? (
        <Botao variante="sucesso" pequeno className="mt-3" disabled={salvando} onClick={() => void resolver(id)}>
          {salvando ? "Marcando..." : "Marcar como resolvida"}
        </Botao>
      ) : null}
    </li>
  );
}

function ListaParticipantes({ titulo, itens }: { titulo: string; itens: Participante[] }) {
  return (
    <Dado rotulo={titulo}>
      {itens.length ? (
        <ul className="m-0 list-none grid gap-2 p-0">
          {itens.map((item, index) => (
            <li key={item.id ?? index}>
              {item.nome}
              {item.area_cargo ? <span className="font-normal text-muted-foreground"> ({item.area_cargo})</span> : null}
              {item.observacao ? (
                <p className="m-0 whitespace-pre-wrap text-xs font-normal text-muted-foreground">{item.observacao}</p>
              ) : null}
            </li>
          ))}
        </ul>
      ) : (
        "-"
      )}
    </Dado>
  );
}

function Historico({ visita }: { visita: Visita }) {
  const eventos = [
    { acao: "Criada", autor: rotuloUsuario(visita.nome_criacao, visita.login_criacao), data: visita.created_at },
    { acao: "Atualizada", autor: rotuloUsuario(null, visita.login_atualizacao), data: visita.updated_at },
    { acao: "ATA enviada", autor: rotuloUsuario(null, visita.login_envio_ata), data: visita.data_envio_ata },
  ];
  return (
    <ul className="m-0 flex list-none flex-wrap gap-x-5 gap-y-1 p-0 text-xs text-muted-foreground">
      {eventos
        .filter((evento) => evento.data)
        .map((evento) => (
          <li key={evento.acao}>
            {evento.acao} por <strong className="text-foreground">{evento.autor || "-"}</strong> em{" "}
            {formatDateTime(evento.data)}
          </li>
        ))}
    </ul>
  );
}

export default function DetalheVisita({
  visita,
  onEditar,
  onExcluir,
  onResolver,
  onVoltar,
  onClose,
}: DetalheVisitaProps) {
  const abertas = pendenciasAbertas(visita).length;

  return (
    <Dialogo
      sobretitulo="Detalhes da visita"
      titulo={visita.carteira}
      largura="g"
      onClose={onVoltar ?? onClose}
      acoes={
        <>
          <SeloStatus status={visita.status_visita} />
          {onVoltar ? <Botao onClick={onVoltar}>Voltar</Botao> : null}
          <Botao variante="contorno" onClick={onEditar}>
            Editar
          </Botao>
          <Botao variante="perigo" onClick={onExcluir}>
            Excluir
          </Botao>
          <Botao onClick={onClose}>Fechar</Botao>
        </>
      }
    >
      <Painel titulo="Agendamento">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Dado rotulo="Data">{formatDate(visita.date)}</Dado>
          <Dado rotulo="Entrada">{horaCurta(visita.horario_entrada)}</Dado>
          <Dado rotulo="Saída">{horaCurta(visita.horario_saida)}</Dado>
          <Dado rotulo="Formato / Local">{visita.local_visita || "-"}</Dado>
        </div>
        <div className="mt-4">
          <Dado rotulo="Motivo da visita">
            <RichTextContent value={visita.motivo_visita} />
          </Dado>
        </div>
      </Painel>
      <div className="grid gap-4 lg:grid-cols-2">
        <Painel titulo="Registro da visita">
          <div className="grid gap-3">
            <Dado rotulo="Resumo da visita">
              <RichTextContent value={visita.resumo_visita} />
            </Dado>
            <Dado rotulo="O que foi feito">
              <RichTextContent value={visita.o_que_foi_feito} />
            </Dado>
            <Dado rotulo="Observações">
              <RichTextContent value={visita.observacoes} />
            </Dado>
          </div>
        </Painel>
        <Painel titulo={abertas ? `Pendências: ${abertas} em aberto` : "Pendências"}>
          {visita.pendencias.length ? (
            <ul className="m-0 list-none grid gap-3 p-0">
              {visita.pendencias.map((item, index) => (
                <PendenciaItem key={item.id ?? index} pendencia={item} onResolver={onResolver} />
              ))}
            </ul>
          ) : (
            <p className="m-0 text-sm text-muted-foreground">Nenhuma pendência registrada.</p>
          )}
        </Painel>
      </div>
      <Painel titulo="Participantes">
        <div className="grid gap-4 sm:grid-cols-2">
          <ListaParticipantes titulo="Internos" itens={participantesDe(visita, "INTERNO")} />
          <ListaParticipantes titulo="Externos" itens={participantesDe(visita, "EXTERNO")} />
        </div>
      </Painel>
      <Historico visita={visita} />
    </Dialogo>
  );
}
