import { CLASSE_CAMPO, CLASSE_ROTULO } from "./CampoFlutuante";

type CampoTextoProps = {
  rotulo: string;
  value: string;
  placeholder?: string;
  /** Com linhas, o campo vira uma área de texto. */
  linhas?: number;
  onChange: (value: string) => void;
};

export default function CampoTexto({ rotulo, value, placeholder, linhas, onChange }: CampoTextoProps) {
  const props = {
    value,
    placeholder,
    onChange: (event: { target: { value: string } }) => onChange(event.target.value),
    className: `mt-1 resize-none ${CLASSE_CAMPO}`,
  };
  return (
    <label className={CLASSE_ROTULO}>
      <span>{rotulo}</span>
      {linhas ? <textarea rows={linhas} {...props} /> : <input {...props} />}
    </label>
  );
}
