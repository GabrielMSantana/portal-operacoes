import { useId } from "react";

import { useFloating } from "@/components/ui/useFloating";
import { normalizeText } from "@/lib/format";
import type { Carteira } from "@/services/agendaApi";

import { CLASSE_CAMPO, CLASSE_ROTULO, Opcao, PainelFlutuante } from "./CampoFlutuante";

type CampoCarteiraProps = {
  carteiras: Carteira[];
  value: string;
  placeholder?: string;
  required?: boolean;
  onChange: (value: string) => void;
};

export default function CampoCarteira({
  carteiras,
  value,
  placeholder = "Todas as carteiras",
  required,
  onChange,
}: CampoCarteiraProps) {
  const { open, setOpen, wrapperProps } = useFloating();
  const inputId = useId();
  const busca = normalizeText(value);
  const nomes = [...new Set(carteiras.map((item) => item.nome_cedente.trim()))].filter(
    (nome) => nome && normalizeText(nome).includes(busca),
  );

  return (
    <div className="relative grid gap-1" {...wrapperProps}>
      <label htmlFor={inputId} className={CLASSE_ROTULO}>
        Carteira
      </label>
      <input
        id={inputId}
        value={value}
        required={required}
        placeholder={placeholder}
        autoComplete="off"
        className={CLASSE_CAMPO}
        onFocus={() => setOpen(true)}
        onChange={(event) => {
          onChange(event.target.value);
          setOpen(true);
        }}
      />
      {open ? (
        <PainelFlutuante rotulo="Carteiras encontradas">
          {nomes.length ? (
            <div className="grid gap-1">
              {nomes.map((nome) => (
                <Opcao
                  key={nome}
                  className="text-left"
                  selecionada={nome === value}
                  onClick={() => {
                    onChange(nome);
                    setOpen(false);
                  }}
                >
                  {nome}
                </Opcao>
              ))}
            </div>
          ) : (
            <p className="m-0 px-2 py-1 text-sm text-muted-foreground">Nenhuma carteira encontrada.</p>
          )}
        </PainelFlutuante>
      ) : null}
    </div>
  );
}
