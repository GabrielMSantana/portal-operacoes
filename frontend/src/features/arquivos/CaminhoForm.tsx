import type { NavegadorArquivos } from "./useNavegadorArquivos";

type CaminhoFormProps = {
  navegador: NavegadorArquivos;
  label: string;
};

export default function CaminhoForm({ navegador, label }: CaminhoFormProps) {
  const { caminho, setCaminho, caminhoValido, carregando, operacao, podeVoltar, buscar, voltar } = navegador;

  return (
    <form
      className="inline-form"
      onSubmit={(event) => {
        event.preventDefault();
        void buscar();
      }}
    >
      <label className="field field--grow">
        <span>{label}</span>
        <input
          value={caminho}
          onChange={(event) => setCaminho(event.target.value)}
          placeholder="Ex.: //servidor/compartilhamento/pasta"
          spellCheck={false}
        />
      </label>
      <div className="arquivos-path-actions">
        <button className="button button--secondary" type="button" disabled={carregando || !podeVoltar} onClick={() => void voltar()}>
          {operacao === "voltar" ? "Voltando..." : "Voltar pasta"}
        </button>
        <button className="button" type="submit" disabled={carregando || !caminhoValido}>
          {operacao === "buscar" ? "Buscando..." : "Buscar pasta"}
        </button>
      </div>
    </form>
  );
}
