import { useState } from "react";

import { formatBytes } from "@/lib/format";
import type { Visita } from "@/services/agendaApi";

import { useAta } from "../../hooks/useAta";
import Botao from "../Botao";
import { Aviso, Painel } from "../Layout";
import AtaDocumento from "./AtaDocumento";
import EnvioAtaDialogo from "./EnvioAtaDialogo";

export default function AtaPrevia({ visita, onVoltar }: { visita: Visita; onVoltar: () => void }) {
  const ata = useAta(visita);
  const [enviando, setEnviando] = useState(false);

  return (
    <div className="grid gap-4">
      <Botao pequeno className="justify-self-start" onClick={onVoltar}>
        Voltar
      </Botao>
      <AtaDocumento ref={ata.documentoRef} visita={visita} />

      <Painel titulo="Anexos complementares">
        <label className="block text-sm text-muted-foreground">
          <span>Opcional: até 5 arquivos de 10 MB para acompanhar a ATA.</span>
          <input
            type="file"
            multiple
            className="mt-2 block w-full text-sm"
            onChange={(event) => {
              ata.adicionarAnexos(Array.from(event.target.files ?? []));
              event.target.value = "";
            }}
          />
        </label>
        <ul className="m-0 mt-3 list-none grid gap-2 p-0">
          {ata.anexos.map((file, index) => (
            <li key={`${file.name}-${index}`} className="flex items-center justify-between gap-3 text-sm">
              <span className="min-w-0 break-words">
                {file.name} <span className="text-muted-foreground">({formatBytes(file.size)})</span>
              </span>
              <Botao variante="perigo" pequeno aria-label={`Remover ${file.name}`} onClick={() => ata.removerAnexo(index)}>
                Remover
              </Botao>
            </li>
          ))}
        </ul>
      </Painel>

      {ata.mensagem ? <Aviso>{ata.mensagem}</Aviso> : null}
      <div className="flex flex-wrap gap-2">
        <Botao variante="primario" className="flex-1" disabled={Boolean(ata.ocupado)} onClick={() => void ata.baixar()}>
          {ata.ocupado === "baixando" ? "Preparando..." : "Baixar PDF"}
        </Botao>
        <Botao className="flex-1" disabled={Boolean(ata.ocupado)} onClick={() => setEnviando(true)}>
          {ata.ocupado === "enviando" ? "Enviando..." : "Enviar"}
        </Botao>
      </div>

      {enviando ? (
        <EnvioAtaDialogo
          carteira={visita.carteira}
          totalAnexos={ata.anexos.length}
          onClose={() => setEnviando(false)}
          onEnviar={(destinatarios) => {
            setEnviando(false);
            void ata.enviar(destinatarios);
          }}
        />
      ) : null}
    </div>
  );
}
