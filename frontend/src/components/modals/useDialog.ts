import { useEffect, useRef } from "react";

const FOCAVEIS =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [contenteditable="true"], [tabindex="0"]';

/** Diálogos abertos, do mais antigo ao mais recente: só o do topo responde ao teclado. */
const abertos: symbol[] = [];
let overflowAnterior = "";

function manterFocoDentro(event: KeyboardEvent, dialog: HTMLElement) {
  const focaveis = Array.from(dialog.querySelectorAll<HTMLElement>(FOCAVEIS));
  const primeiro = focaveis[0];
  const ultimo = focaveis[focaveis.length - 1];
  const fora = !dialog.contains(document.activeElement);

  if (!primeiro) {
    event.preventDefault();
  } else if (event.shiftKey && (fora || document.activeElement === primeiro || document.activeElement === dialog)) {
    event.preventDefault();
    ultimo.focus();
  } else if (!event.shiftKey && (fora || document.activeElement === ultimo)) {
    event.preventDefault();
    primeiro.focus();
  }
}

/** Foco, Escape e trava de rolagem de um diálogo, inclusive quando há outro por cima. */
export function useDialog<T extends HTMLElement>(open: boolean, onClose: () => void) {
  const dialogRef = useRef<T | null>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!open) return;

    const id = Symbol("dialogo");
    const focoAnterior = document.activeElement as HTMLElement | null;
    if (!abertos.length) {
      overflowAnterior = document.body.style.overflow;
      document.body.style.overflow = "hidden";
    }
    abertos.push(id);
    if (!dialogRef.current?.contains(focoAnterior)) dialogRef.current?.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (abertos[abertos.length - 1] !== id || event.defaultPrevented) return;
      if (event.key === "Tab" && dialogRef.current) manterFocoDentro(event, dialogRef.current);
      if (event.key !== "Escape") return;
      event.preventDefault();
      onCloseRef.current();
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      abertos.splice(abertos.indexOf(id), 1);
      if (!abertos.length) document.body.style.overflow = overflowAnterior;
      focoAnterior?.focus?.();
    };
  }, [open]);

  return dialogRef;
}
