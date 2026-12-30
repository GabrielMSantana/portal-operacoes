import { useId } from "react";

import { useFloating } from "@/components/ui/useFloating";

import { CLASSE_CAMPO, CLASSE_ROTULO, Opcao, PainelFlutuante } from "./CampoFlutuante";

const HORAS = Array.from({ length: 24 }, (_, index) => String(index).padStart(2, "0"));
const MINUTOS = Array.from({ length: 12 }, (_, index) => String(index * 5).padStart(2, "0"));

export function normalizarHora(value: string) {
  const digits = value.replace(/\D/g, "").slice(0, 4);
  return digits.length <= 2 ? digits : `${digits.slice(0, 2)}:${digits.slice(2)}`;
}

type CampoHoraProps = { rotulo: string; value: string; onChange: (value: string) => void };

export default function CampoHora({ rotulo, value, onChange }: CampoHoraProps) {
  const { open, setOpen, wrapperProps } = useFloating();
  const inputId = useId();
  const [hora = "00", minuto = "00"] = value.split(":");
  const minutos = MINUTOS.includes(minuto) || minuto.length < 2 ? MINUTOS : [...MINUTOS, minuto].sort();

  return (
    <div className="relative grid gap-1" {...wrapperProps}>
      <label htmlFor={inputId} className={CLASSE_ROTULO}>
        {rotulo}
      </label>
      <input
        id={inputId}
        value={value}
        onChange={(event) => onChange(normalizarHora(event.target.value))}
        onFocus={() => setOpen(true)}
        placeholder="HH:MM"
        inputMode="numeric"
        autoComplete="off"
        maxLength={5}
        className={CLASSE_CAMPO}
      />
      {open ? (
        <PainelFlutuante rotulo={`Opções de ${rotulo.toLowerCase()}`} className="grid w-full grid-cols-2 gap-3">
          <div className="grid max-h-56 grid-cols-3 gap-1 overflow-y-auto" role="group" aria-label="Hora">
            {HORAS.map((item) => (
              <Opcao key={item} selecionada={item === hora} onClick={() => onChange(`${item}:${minuto}`)}>
                {item}
              </Opcao>
            ))}
          </div>
          <div className="grid max-h-56 grid-cols-2 content-start gap-1 overflow-y-auto" role="group" aria-label="Minuto">
            {minutos.map((item) => (
              <Opcao
                key={item}
                selecionada={item === minuto}
                onClick={() => {
                  onChange(`${hora}:${item}`);
                  setOpen(false);
                }}
              >
                {item}
              </Opcao>
            ))}
          </div>
        </PainelFlutuante>
      ) : null}
    </div>
  );
}
