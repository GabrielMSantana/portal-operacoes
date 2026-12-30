import { formatDate } from "@/lib/dates";
import { APP_NAME } from "@/lib/navigation";
import { escapeHtml, sanitizeRichText } from "@/lib/richText";
import type { Visita } from "@/services/agendaApi";

import { geradoEm, montarDocumento, rodapeDocumento } from "./documento";
import { resumirVisitas } from "./relatorio";
import { faixaHorario, isPendenciaAberta, type FiltrosVisita } from "./visita";

/** Marca um trecho que já é HTML seguro; todo o resto passa por `escapeHtml`. */
type Html = { html: string };
type Celula = string | number | Html;

const html = (value: string): Html => ({ html: value });
const texto = (value: Celula) => (typeof value === "object" ? value.html : escapeHtml(value));
const forte = (value: string) => html(`<strong>${escapeHtml(value)}</strong>`);

function caixas(classe: string, itens: Array<[string, Celula]>) {
  const conteudo = itens.map(([rotulo, valor]) => `<div><dt>${escapeHtml(rotulo)}</dt><dd>${texto(valor)}</dd></div>`);
  return `<dl class="documento__caixas ${classe}">${conteudo.join("")}</dl>`;
}

function tabela(titulo: string, colunas: Array<[string, string?]>, linhas: Celula[][]) {
  if (!linhas.length) return "";
  const cabecalho = colunas.map(([rotulo, largura]) => `<th${largura ? ` style="width: ${largura}"` : ""}>${rotulo}</th>`);
  const corpo = linhas.map((linha) => `<tr>${linha.map((celula) => `<td>${texto(celula)}</td>`).join("")}</tr>`);
  return `<section><h2>${titulo}</h2><table><thead><tr>${cabecalho.join("")}</tr></thead><tbody>${corpo.join("")}</tbody></table></section>`;
}

function seloStatus(status: string) {
  return html(`<span class="documento__status documento__status--${escapeHtml(status.toLowerCase())}">${escapeHtml(status)}</span>`);
}

export function montarRelatorioHtml(visitas: Visita[], filtros: Omit<FiltrosVisita, "pendencias">) {
  const resumo = resumirVisitas(visitas);
  const periodo = `${formatDate(filtros.inicio)} a ${formatDate(filtros.fim)}`;
  const linhasPendencias = visitas.flatMap((visita) =>
    visita.pendencias.map((item) => [
      formatDate(visita.date),
      forte(visita.carteira || "-"),
      item.descricao,
      item.responsavel || "-",
      isPendenciaAberta(item) ? "Pendente" : "Resolvida",
    ]),
  );

  const corpo = `
    <article class="documento">
      <header>
        <div>
          <p class="documento__marca">${escapeHtml(APP_NAME)}</p>
          <h1>Relatório de visitas</h1>
          <p>Agenda de visitas | ${escapeHtml(periodo)}</p>
        </div>
        <p class="documento__dados"><strong>Documento</strong><br />Relatório gerencial<br />Gerado em ${geradoEm()}</p>
      </header>
      <section>
        <h2>Filtros aplicados</h2>
        ${caixas("documento__caixas--filtros", [
          ["Data inicial", formatDate(filtros.inicio)],
          ["Data final", formatDate(filtros.fim)],
          ["Carteira", filtros.carteira.trim() || "Todas"],
          ["Status", filtros.status || "Todos"],
        ])}
      </section>
      <section>
        <h2>Resumo executivo</h2>
        ${caixas("documento__caixas--metricas", [
          ["Total de visitas", resumo.total],
          ["Carteiras", resumo.carteiras],
          ["Realizadas", resumo.realizadas],
          ["Taxa de realização", `${resumo.taxaRealizacao}%`],
          ["Visitas com pendência aberta", resumo.comPendencia],
          ["Pendências registradas", resumo.pendencias],
        ])}
        <p>Status no período: ${resumo.porStatus.map((item) => `<strong>${item.status}</strong> ${item.total}`).join(" | ")}</p>
      </section>
      ${tabela(
        "Resumo por carteira",
        [["Carteira"], ["Visitas", "14%"], ["Realizadas", "14%"], ["Pendências", "18%"]],
        resumo.porCarteira.length > 1
          ? resumo.porCarteira.map((item) => [forte(item.carteira), item.visitas, item.realizadas, item.pendencias])
          : [],
      )}
      ${tabela(
        "Pendências registradas",
        [["Data", "10%"], ["Carteira", "22%"], ["Pendência"], ["Responsável", "18%"], ["Situação", "11%"]],
        linhasPendencias,
      )}
      ${tabela(
        "Visitas encontradas",
        [["Data", "10%"], ["Horário", "11%"], ["Carteira", "18%"], ["Local / Formato", "15%"], ["Status", "11%"], ["Motivo"]],
        visitas.map((visita) => [
          formatDate(visita.date),
          faixaHorario(visita),
          forte(visita.carteira || "-"),
          visita.local_visita || "-",
          seloStatus(visita.status_visita),
          html(`<div class="rich-text-content">${sanitizeRichText(visita.motivo_visita) || "-"}</div>`),
        ]),
      )}
      <footer>${escapeHtml(rodapeDocumento())}</footer>
    </article>`;

  return montarDocumento({ titulo: "Relatório de visitas", corpo, paisagem: true });
}
