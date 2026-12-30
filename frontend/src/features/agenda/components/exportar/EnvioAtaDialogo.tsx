import { useState } from "react";

import { parseDestinatarios } from "../../model/destinatarios";
import Botao from "../Botao";
import CampoTexto from "../campos/CampoTexto";
import ConfirmacaoDialogo from "../ConfirmacaoDialogo";
import Dialogo from "../Dialogo";
import { Aviso } from "../Layout";
import { SeloDestaque } from "../Selos";

type Etapa = "opcoes" | "destinatarios" | "confirmacao";

type EnvioAtaDialogoProps = {
  carteira: string;
  totalAnexos: number;
  onEnviar: (destinatarios: string[]) => void;
  onClose: () => void;
};

type OpcaoEnvioProps = { titulo: string; descricao: string; onClick: () => void };

function OpcaoEnvio({ titulo, descricao, onClick }: OpcaoEnvioProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="agenda-pressable cursor-pointer rounded-xl border border-border bg-secondary/35 p-4 text-left hover:border-primary/50 hover:bg-muted"
    >
      <strong className="block text-sm text-foreground">{titulo}</strong>
      <span className="mt-1 block text-xs text-muted-foreground">{descricao}</span>
    </button>
  );
}

function Emails({ emails }: { emails: string[] }) {
  return (
    <div className="flex flex-wrap gap-2">
      {emails.map((email) => (
        <SeloDestaque key={email}>{email}</SeloDestaque>
      ))}
    </div>
  );
}

export default function EnvioAtaDialogo({ carteira, totalAnexos, onEnviar, onClose }: EnvioAtaDialogoProps) {
  const [etapa, setEtapa] = useState<Etapa>("opcoes");
  const [manual, setManual] = useState(false);
  const [texto, setTexto] = useState("");
  const { emails, error } = parseDestinatarios(texto);

  function escolher(comLista: boolean) {
    setManual(!comLista);
    setEtapa(comLista ? "confirmacao" : "destinatarios");
  }

  if (etapa === "opcoes") {
    return (
      <Dialogo
        sobretitulo="Enviar ata"
        titulo="Como deseja enviar?"
        onClose={onClose}
        rodape={<Botao onClick={onClose}>Cancelar</Botao>}
      >
        <div className="grid gap-3">
          <OpcaoEnvio
            titulo="Enviar para gerência/diretoria"
            descricao="Usa a lista padrão configurada no servidor."
            onClick={() => escolher(true)}
          />
          <OpcaoEnvio
            titulo="Escolher destinatários"
            descricao="Informe os e-mails que devem receber esta ATA."
            onClick={() => escolher(false)}
          />
        </div>
      </Dialogo>
    );
  }

  if (etapa === "destinatarios") {
    return (
      <Dialogo
        sobretitulo="Destinatários"
        titulo="Escolher destinatários"
        descricao="Separe os e-mails por vírgula, ponto e vírgula, espaço ou quebra de linha."
        onClose={() => setEtapa("opcoes")}
        rodape={
          <>
            <Botao onClick={() => setEtapa("opcoes")}>Voltar</Botao>
            <Botao variante="primario" disabled={!emails.length} onClick={() => setEtapa("confirmacao")}>
              Continuar
            </Botao>
          </>
        }
      >
        <CampoTexto
          rotulo="E-mails"
          linhas={4}
          value={texto}
          placeholder="pessoa1@example.com; pessoa2@example.com"
          onChange={setTexto}
        />
        {error ? <Aviso erro>{error}</Aviso> : <Emails emails={emails} />}
      </Dialogo>
    );
  }

  return (
    <ConfirmacaoDialogo
      sobretitulo="Enviar ata"
      titulo="Confirmar envio?"
      confirmar="Confirmar envio"
      onClose={() => setEtapa(manual ? "destinatarios" : "opcoes")}
      onConfirm={() => onEnviar(manual ? emails : [])}
    >
      <p className="m-0 mb-3">
        A ATA da carteira <strong className="text-foreground">{carteira}</strong> será enviada para{" "}
        {manual ? `${emails.length} destinatário(s)` : "a gerência/diretoria"},{" "}
        {totalAnexos ? `com ${totalAnexos} anexo(s) complementar(es)` : "sem anexos complementares"}.
      </p>
      {manual ? <Emails emails={emails} /> : null}
    </ConfirmacaoDialogo>
  );
}
