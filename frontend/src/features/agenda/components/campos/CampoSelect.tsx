import type { OpcaoSelect } from "../../model/visita";
import { CampoFlutuante, Opcao } from "./CampoFlutuante";

type CampoSelectProps = { rotulo: string; value: string; options: OpcaoSelect[]; onChange: (value: string) => void };

export default function CampoSelect({ rotulo, value, options, onChange }: CampoSelectProps) {
  return (
    <CampoFlutuante
      rotulo={rotulo}
      texto={options.find((option) => option.value === value)?.label ?? "Selecione"}
      painel={(fechar) => (
        <div className="grid gap-1">
          {options.map((option) => (
            <Opcao
              key={option.value}
              className="text-left"
              selecionada={option.value === value}
              onClick={() => {
                onChange(option.value);
                fechar();
              }}
            >
              {option.label}
            </Opcao>
          ))}
        </div>
      )}
    />
  );
}
