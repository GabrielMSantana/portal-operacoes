import type { Escolha } from "../model/novoChamado";

type EscolhaFieldProps = {
  name: string;
  label: string;
  hint?: string;
  value: Escolha;
  onChange: (value: boolean) => void;
};

export function EscolhaField({ name, label, hint, value, onChange }: EscolhaFieldProps) {
  return (
    <fieldset className="escolha">
      <legend>{label}</legend>
      {hint ? <p className="field-hint">{hint}</p> : null}
      <div className="escolha__opcoes">
        {[true, false].map((opcao) => (
          <label key={String(opcao)} className={`escolha__opcao${value === opcao ? " escolha__opcao--ativa" : ""}`}>
            <input type="radio" name={name} checked={value === opcao} onChange={() => onChange(opcao)} />
            <span>{opcao ? "Sim" : "Não"}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

type ListaFieldProps = {
  label: string;
  singular: string;
  hint?: string;
  values: string[];
  onChange: (values: string[]) => void;
};

export function ListaField({ label, singular, hint, values, onChange }: ListaFieldProps) {
  return (
    <fieldset className="escolha">
      <legend>{label}</legend>
      {hint ? <p className="field-hint">{hint}</p> : null}
      {values.map((value, index) => (
        <div key={index} className="lista-field__row field">
          <input
            value={value}
            aria-label={`${singular} ${index + 1}`}
            placeholder={`Informe ${singular} ${index + 1}`}
            onChange={(event) => onChange(values.map((item, position) => (position === index ? event.target.value : item)))}
          />
          {values.length > 1 ? (
            <button
              className="button button--ghost-neutral"
              type="button"
              aria-label={`Remover ${singular} ${index + 1}`}
              onClick={() => onChange(values.filter((_, position) => position !== index))}
            >
              Remover
            </button>
          ) : null}
        </div>
      ))}
      <button className="button button--ghost-neutral" type="button" onClick={() => onChange([...values, ""])}>
        + Adicionar {singular}
      </button>
    </fieldset>
  );
}
