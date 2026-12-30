import { useMemo, useState } from "react";

import { formatDate, parseApiDate, toDateInput } from "@/lib/dates";
import type { Visita, VisitaPayload } from "@/services/agendaApi";

import AgendaHeader from "./components/AgendaHeader";
import CalendarioMensal from "./components/CalendarioMensal";
import ConfirmacaoDialogo from "./components/ConfirmacaoDialogo";
import DetalheVisita from "./components/DetalheVisita";
import ExportarDialogo from "./components/exportar/ExportarDialogo";
import VisitaFormDialogo from "./components/formulario/VisitaFormDialogo";
import { ListaVisitasDialogo, PendenciasDialogo } from "./components/ListasDialogo";
import PainelLateral from "./components/PainelLateral";
import VisitasDoDia from "./components/VisitasDoDia";
import { useAgenda } from "./hooks/useAgenda";
import { agruparPorDia, FILTROS_VAZIOS, filtrarVisitas, proximasDoMes } from "./model/visita";
import { formDaVisita, formVazio, type VisitaForm } from "./model/visitaForm";

/** Um diálogo por vez; a exclusão abre por cima do que estiver na tela. */
type Tela =
  | { tipo: "form"; inicial: VisitaForm; visitaId?: number }
  | { tipo: "detalhe"; visitaId: number; veioDosFiltros?: boolean }
  | { tipo: "resultados" | "proximas" | "pendencias" | "exportar" };

export default function AgendaPage() {
  const agenda = useAgenda();
  const [mes, setMes] = useState(() => new Date());
  const [dia, setDia] = useState(() => toDateInput());
  const [filtros, setFiltros] = useState(FILTROS_VAZIOS);
  const [tela, setTela] = useState<Tela | null>(null);
  const [paraExcluir, setParaExcluir] = useState<Visita | null>(null);

  const filtradas = useMemo(() => filtrarVisitas(agenda.visitas, filtros), [agenda.visitas, filtros]);
  const porDia = useMemo(() => agruparPorDia(filtradas), [filtradas]);
  const proximas = proximasDoMes(filtradas, toDateInput());
  const mesAtual = toDateInput(mes).slice(0, 7);
  const detalhe = tela?.tipo === "detalhe" ? agenda.visitas.find((visita) => visita.id === tela.visitaId) : undefined;

  const fechar = () => setTela(null);
  const abrirDetalhe = (visita: Visita) => setTela({ tipo: "detalhe", visitaId: visita.id });

  function selecionarDia(data: string) {
    setDia(data);
    setMes(parseApiDate(data) ?? new Date());
  }

  function editar(visita: Visita) {
    selecionarDia(visita.date);
    setTela({ tipo: "form", inicial: formDaVisita(visita), visitaId: visita.id });
  }

  async function salvar(payload: VisitaPayload, visitaId?: number) {
    const salvo = await agenda.salvar(payload, visitaId);
    if (salvo) {
      selecionarDia(payload.date);
      fechar();
    }
    return salvo;
  }

  async function excluir(visita: Visita) {
    if (!(await agenda.excluir(visita.id))) return;
    setParaExcluir(null);
    fechar();
  }

  return (
    <div className="grid gap-6 text-foreground">
      <AgendaHeader
        visitasDoMes={filtradas.filter((visita) => visita.date.startsWith(mesAtual))}
        carteiras={agenda.carteiras}
        filtros={filtros}
        encontradas={filtradas.length}
        onChange={setFiltros}
        onAplicar={() => setTela({ tipo: "resultados" })}
      />

      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        <div className="grid gap-4">
          <CalendarioMensal mes={mes} selecionado={dia} visitasPorDia={porDia} onMes={setMes} onSelecionar={selecionarDia} />
          <VisitasDoDia
            dia={dia}
            visitas={porDia.get(dia) ?? []}
            loading={agenda.loading}
            error={agenda.error}
            onOpen={abrirDetalhe}
            onEditar={editar}
            onExcluir={setParaExcluir}
          />
        </div>
        <PainelLateral
          pendencias={agenda.pendencias}
          proximas={proximas}
          onNova={() => setTela({ tipo: "form", inicial: formVazio(dia) })}
          onExportar={() => setTela({ tipo: "exportar" })}
          onOpen={abrirDetalhe}
          onVerPendencias={() => setTela({ tipo: "pendencias" })}
          onVerProximas={() => setTela({ tipo: "proximas" })}
        />
      </div>

      {tela?.tipo === "form" ? (
        <VisitaFormDialogo
          inicial={tela.inicial}
          editando={Boolean(tela.visitaId)}
          carteiras={agenda.carteiras}
          onSalvar={(payload) => salvar(payload, tela.visitaId)}
          onClose={fechar}
        />
      ) : null}

      {tela?.tipo === "resultados" ? (
        <ListaVisitasDialogo
          sobretitulo="Resultado dos filtros"
          titulo={`${filtradas.length} visita(s) encontrada(s)`}
          vazio="Nenhuma visita encontrada para os filtros selecionados."
          visitas={filtradas}
          onOpen={(visita) => setTela({ tipo: "detalhe", visitaId: visita.id, veioDosFiltros: true })}
          onLimpar={() => {
            setFiltros(FILTROS_VAZIOS);
            fechar();
          }}
          onClose={fechar}
        />
      ) : null}

      {tela?.tipo === "proximas" ? (
        <ListaVisitasDialogo
          sobretitulo="Acompanhamento"
          titulo="Próximas agendas"
          vazio="Nenhuma visita agendada até o fim do mês."
          visitas={proximas}
          onOpen={abrirDetalhe}
          onClose={fechar}
        />
      ) : null}

      {tela?.tipo === "pendencias" ? (
        <PendenciasDialogo
          pendencias={agenda.pendencias}
          onOpen={(visitaId) => setTela({ tipo: "detalhe", visitaId })}
          onClose={fechar}
        />
      ) : null}

      {tela?.tipo === "exportar" ? (
        <ExportarDialogo visitas={agenda.visitas} carteiras={agenda.carteiras} onClose={fechar} />
      ) : null}

      {tela?.tipo === "detalhe" && detalhe ? (
        <DetalheVisita
          visita={detalhe}
          onEditar={() => editar(detalhe)}
          onExcluir={() => setParaExcluir(detalhe)}
          onResolver={(pendenciaId) => agenda.resolver(detalhe.id, pendenciaId)}
          onVoltar={tela.veioDosFiltros ? () => setTela({ tipo: "resultados" }) : undefined}
          onClose={fechar}
        />
      ) : null}

      {paraExcluir ? (
        <ConfirmacaoDialogo
          sobretitulo="Excluir visita"
          titulo="Confirmar exclusão?"
          confirmar="Excluir visita"
          perigo
          onConfirm={() => excluir(paraExcluir)}
          onClose={() => setParaExcluir(null)}
        >
          A visita de <strong className="text-foreground">{paraExcluir.carteira}</strong> em{" "}
          <strong className="text-foreground">{formatDate(paraExcluir.date)}</strong> será removida da agenda.
        </ConfirmacaoDialogo>
      ) : null}
    </div>
  );
}
