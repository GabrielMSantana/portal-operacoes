import { useId, useState } from "react";

import { useFloating } from "@/components/ui/useFloating";
import { normalizeText } from "@/lib/format";
import type { DemandaPlataforma } from "@/services/chamadosApi";

type PlataformaComboboxProps = {
  value: string;
  plataformas: DemandaPlataforma[];
  onChange: (value: string) => void;
  onCreate: (nome: string) => Promise<string | null>;
};

export function plataformaCadastrada(plataformas: DemandaPlataforma[], nome: string) {
  return plataformas.some((item) => normalizeText(item.nm_plataforma) === normalizeText(nome));
}

export default function PlataformaCombobox({ value, plataformas, onChange, onCreate }: PlataformaComboboxProps) {
  const listId = useId();
  const { open, setOpen, wrapperProps } = useFloating();
  const [creating, setCreating] = useState(false);
  const busca = value.trim();
  const opcoes = plataformas.filter((item) => normalizeText(item.nm_plataforma).includes(normalizeText(busca)));

  function selecionar(nome: string) {
    onChange(nome);
    setOpen(false);
  }

  async function criar() {
    setCreating(true);
    const nome = await onCreate(busca);
    setCreating(false);
    if (nome) selecionar(nome);
  }

  return (
    <div className="field combobox" {...wrapperProps}>
      <label htmlFor={`${listId}-input`}>Plataforma</label>
      <input
        id={`${listId}-input`}
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        autoComplete="off"
        value={value}
        onFocus={() => setOpen(true)}
        onChange={(event) => {
          onChange(event.target.value);
          setOpen(true);
        }}
        placeholder="Pesquise a plataforma"
      />
      {open ? (
        <div className="combobox__menu" id={listId} role="listbox" aria-label="Plataformas">
          {opcoes.map((item) => (
            <button
              key={item.id_plataforma}
              className="combobox__option"
              type="button"
              role="option"
              aria-selected={item.nm_plataforma === value}
              onClick={() => selecionar(item.nm_plataforma)}
            >
              {item.nm_plataforma}
            </button>
          ))}
          {!opcoes.length ? <span className="combobox__empty">Nenhuma plataforma encontrada</span> : null}
          {busca && !plataformaCadastrada(plataformas, busca) ? (
            <button className="combobox__create" type="button" disabled={creating} onClick={() => void criar()}>
              {creating ? "Criando..." : `Criar "${busca}"`}
            </button>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
