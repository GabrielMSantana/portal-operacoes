import { ReactNode, useId } from "react";

import { useFloating } from "@/components/ui/useFloating";

export const CLASSE_CAMPO =
  "w-full rounded-md border border-border bg-input px-3 py-2 text-left text-sm font-semibold text-foreground hover:border-primary/60 focus:border-primary";
export const CLASSE_ROTULO = "block text-sm font-semibold text-muted-foreground";

type CampoFlutuanteProps = {
  rotulo: string;
  texto: string;
  icone?: "calendario" | "seta";
  larguraPainel?: string;
  painel: (fechar: () => void) => ReactNode;
};

/** Botão com aparência de campo que abre um painel de escolha logo abaixo. */
export function CampoFlutuante({ rotulo, texto, icone = "seta", larguraPainel = "w-full", painel }: CampoFlutuanteProps) {
  const { open, setOpen, wrapperProps } = useFloating();
  const labelId = useId();

  return (
    <div className="relative grid gap-1" {...wrapperProps}>
      <span id={labelId} className={CLASSE_ROTULO}>
        {rotulo}
      </span>
      <button
        type="button"
        aria-labelledby={`${labelId} ${labelId}-valor`}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className={`agenda-pressable flex cursor-pointer items-center justify-between gap-2 ${CLASSE_CAMPO}`}
      >
        <span id={`${labelId}-valor`}>{texto}</span>
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          className="h-4 w-4 shrink-0 text-muted-foreground"
          aria-hidden="true"
        >
          {icone === "calendario" ? (
            <path d="M8 3.5v3M16 3.5v3M4 9h16M6 5h12a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Z" />
          ) : (
            <path d={open ? "m6 15 6-6 6 6" : "m6 9 6 6 6-6"} />
          )}
        </svg>
      </button>
      {open ? (
        <PainelFlutuante rotulo={rotulo} className={larguraPainel}>
          {painel(() => setOpen(false))}
        </PainelFlutuante>
      ) : null}
    </div>
  );
}

type PainelFlutuanteProps = { rotulo: string; className?: string; children: ReactNode };

export function PainelFlutuante({ rotulo, className = "w-full", children }: PainelFlutuanteProps) {
  return (
    <div
      role="group"
      aria-label={rotulo}
      className={`agenda-pop-in absolute left-0 top-full z-20 mt-2 max-h-72 max-w-[calc(100vw-4rem)] overflow-y-auto rounded-xl border border-border bg-card p-2 shadow-2xl ${className}`}
    >
      {children}
    </div>
  );
}

type OpcaoProps = { selecionada?: boolean; onClick: () => void; className?: string; children: ReactNode; rotulo?: string };

export function Opcao({ selecionada = false, onClick, className = "", children, rotulo }: OpcaoProps) {
  return (
    <button
      type="button"
      aria-pressed={selecionada}
      aria-label={rotulo}
      onClick={onClick}
      className={[
        "agenda-pressable cursor-pointer rounded-md border px-2 py-1.5 text-sm font-semibold",
        selecionada
          ? "border-primary bg-accent text-white"
          : "border-border bg-secondary/35 text-foreground hover:border-primary/60 hover:bg-primary/20",
        className,
      ].join(" ")}
    >
      {children}
    </button>
  );
}

type NavegacaoProps = { titulo: string; anterior: string; proximo: string; onMover: (passo: 1 | -1) => void };

export function Navegacao({ titulo, anterior, proximo, onMover }: NavegacaoProps) {
  const classe =
    "h-8 w-8 cursor-pointer rounded-full border border-border bg-secondary/40 text-sm text-foreground hover:border-primary/50 hover:bg-muted";
  return (
    <div className="mb-2 flex items-center justify-between gap-2">
      <button type="button" className={classe} aria-label={anterior} onClick={() => onMover(-1)}>
        ‹
      </button>
      <strong className="text-sm text-foreground first-letter:uppercase" aria-live="polite">
        {titulo}
      </strong>
      <button type="button" className={classe} aria-label={proximo} onClick={() => onMover(1)}>
        ›
      </button>
    </div>
  );
}
