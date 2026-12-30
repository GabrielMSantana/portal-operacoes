import { forwardRef, ReactNode } from "react";

import { formatDate } from "@/lib/dates";
import { APP_NAME } from "@/lib/navigation";
import { isRichTextEmpty } from "@/lib/richText";
import type { Participante, Visita } from "@/services/agendaApi";

import { codigoAta, geradoEm, rodapeDocumento } from "../../model/documento";
import { faixaHorario, participantesDe, rotuloUsuario } from "../../model/visita";
import RichTextContent from "../RichTextContent";

function Secao({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section>
      <h2>{titulo}</h2>
      {children}
    </section>
  );
}

function SecaoTexto({ titulo, value }: { titulo: string; value?: string | null }) {
  if (isRichTextEmpty(value)) return null;
  return (
    <Secao titulo={titulo}>
      <RichTextContent value={value} />
    </Secao>
  );
}

function Representantes({ titulo, itens }: { titulo: string; itens: Participante[] }) {
  if (!itens.length) return null;
  return (
    <div>
      <strong>{titulo}</strong>
      <ul>
        {itens.map((item, index) => (
          <li key={item.id ?? index}>
            <strong>{item.nome}</strong>
            {item.area_cargo ? ` (${item.area_cargo})` : ""}
            {item.observacao ? <p>{item.observacao}</p> : null}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Folha da ata: a mesma marcação aparece na prévia e vira o PDF. */
const AtaDocumento = forwardRef<HTMLElement, { visita: Visita }>(function AtaDocumento({ visita }, ref) {
  const identificacao = [
    ["Cliente / Carteira", visita.carteira],
    ["Data", formatDate(visita.date)],
    ["Horário", faixaHorario(visita)],
    ["Local / Formato", visita.local_visita],
    ["Responsável pelo registro", rotuloUsuario(visita.nome_criacao, visita.login_criacao)],
  ].filter(([, valor]) => valor);

  return (
    <article ref={ref} className="documento">
      <header>
        <div>
          <p className="documento__marca">{APP_NAME}</p>
          <h1>Ata de reunião</h1>
          <p>Agenda de visitas</p>
        </div>
        <p className="documento__dados">
          <strong>Documento</strong>
          <br />
          {codigoAta(visita.id)}
          <br />
          Gerado em {geradoEm()}
        </p>
      </header>

      <Secao titulo="Identificação da reunião">
        <dl>
          {identificacao.map(([rotulo, valor]) => (
            <div key={rotulo}>
              <dt>{rotulo}</dt>
              <dd>{valor}</dd>
            </div>
          ))}
        </dl>
      </Secao>
      <SecaoTexto titulo="Pauta" value={visita.motivo_visita} />
      {visita.participantes.length ? (
        <Secao titulo="Participantes">
          <div className="documento__participantes">
            <Representantes titulo="Representantes internos" itens={participantesDe(visita, "INTERNO")} />
            <Representantes titulo="Representantes externos" itens={participantesDe(visita, "EXTERNO")} />
          </div>
        </Secao>
      ) : null}
      <SecaoTexto titulo="Registro das discussões" value={visita.resumo_visita} />
      <SecaoTexto titulo="Deliberações e decisões" value={visita.o_que_foi_feito} />
      {visita.pendencias.length ? (
        <Secao titulo="Encaminhamentos e pendências">
          <table>
            <thead>
              <tr>
                <th>Pendência</th>
                <th>Responsável</th>
                <th>Observação</th>
              </tr>
            </thead>
            <tbody>
              {visita.pendencias.map((item, index) => (
                <tr key={item.id ?? index}>
                  <td>{item.descricao}</td>
                  <td>{item.responsavel || "-"}</td>
                  <td>{item.observacao || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Secao>
      ) : null}
      <SecaoTexto titulo="Observações finais" value={visita.observacoes} />
      <footer>{rodapeDocumento()}</footer>
    </article>
  );
});

export default AtaDocumento;
