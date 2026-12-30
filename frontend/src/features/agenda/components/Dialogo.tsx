import { ReactNode, useId } from "react";
import { createPortal } from "react-dom";

import { useDialog } from "@/components/modals/useDialog";

import { Sobretitulo } from "./Layout";

const LARGURAS = { p: "max-w-[480px]", m: "max-w-[760px]", g: "max-w-[980px]" };

type DialogoProps = {
  sobretitulo: string;
  titulo: string;
  descricao?: string;
  largura?: keyof typeof LARGURAS;
  /** Ações ao lado do título. */
  acoes?: ReactNode;
  rodape?: ReactNode;
  onClose: () => void;
  children?: ReactNode;
};

export default function Dialogo({
  sobretitulo,
  titulo,
  descricao,
  largura = "p",
  acoes,
  rodape,
  onClose,
  children,
}: DialogoProps) {
  const titleId = useId();
  const dialogRef = useDialog<HTMLDivElement>(true, onClose);

  return createPortal(
    <div className="agenda-fade-in fixed inset-0 z-[1000] flex items-center justify-center bg-background/80 p-4 backdrop-blur-sm">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={`agenda-pop-in flex max-h-full w-full flex-col gap-5 overflow-y-auto overscroll-contain rounded-2xl border border-border bg-card p-5 text-foreground shadow-2xl outline-none ${LARGURAS[largura]}`}
      >
        <header className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <Sobretitulo>{sobretitulo}</Sobretitulo>
            <h2 id={titleId} className="m-0 mt-1 text-xl font-bold">
              {titulo}
            </h2>
            {descricao ? <p className="m-0 mt-2 text-sm leading-6 text-muted-foreground">{descricao}</p> : null}
          </div>
          {acoes ? <div className="flex flex-wrap items-center gap-2">{acoes}</div> : null}
        </header>
        {children}
        {rodape ? <footer className="flex flex-wrap justify-end gap-2">{rodape}</footer> : null}
      </div>
    </div>,
    document.body,
  );
}
