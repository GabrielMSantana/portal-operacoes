import { FocusEvent, KeyboardEvent, useEffect, useRef, useState } from "react";

/** Abre e fecha um painel ligado a um campo: fecha ao clicar fora, ao sair com Tab e com Escape. */
export function useFloating() {
  const ref = useRef<HTMLDivElement | null>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    function closeOutside(event: PointerEvent) {
      if (!ref.current?.contains(event.target as Node)) setOpen(false);
    }
    window.addEventListener("pointerdown", closeOutside);
    return () => window.removeEventListener("pointerdown", closeOutside);
  }, [open]);

  const wrapperProps = {
    ref,
    onBlur: (event: FocusEvent) => {
      if (event.relatedTarget && !ref.current?.contains(event.relatedTarget)) setOpen(false);
    },
    onKeyDown: (event: KeyboardEvent) => {
      if (event.key !== "Escape" || !open) return;
      // Fecha só o painel; o diálogo em volta ignora eventos já tratados.
      event.preventDefault();
      setOpen(false);
    },
  };

  return { open, setOpen, wrapperProps };
}
