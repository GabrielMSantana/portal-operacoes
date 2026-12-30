import { FormEvent, useState } from "react";

import type { AcoesChamado } from "../hooks/useAcoesChamado";

export default function RetornoForm({ acoes }: { acoes: AcoesChamado }) {
  const [mensagem, setMensagem] = useState("");
  const enviando = acoes.acao === "retorno";

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (mensagem.trim() && (await acoes.enviarRetorno(mensagem))) setMensagem("");
  }

  return (
    <form className="chamados-panel" onSubmit={(event) => void handleSubmit(event)}>
      <label className="field">
        <span>Informações para continuidade</span>
        <textarea
          rows={5}
          value={mensagem}
          onChange={(event) => setMensagem(event.target.value)}
          placeholder="Descreva aqui as informações solicitadas para o chamado continuar."
          required
        />
      </label>
      <div className="page-header__actions">
        <button className="button" type="submit" disabled={enviando || !mensagem.trim()}>
          {enviando ? "Enviando..." : "Enviar informações"}
        </button>
      </div>
    </form>
  );
}
