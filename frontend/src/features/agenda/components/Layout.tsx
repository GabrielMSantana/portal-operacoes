import { ReactNode } from "react";

export function Sobretitulo({ children }: { children: ReactNode }) {
  return <p className="m-0 text-xs font-semibold uppercase tracking-widest text-primary">{children}</p>;
}

export function Cartao({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-border bg-card p-5 shadow-xl ${className}`}>{children}</section>
  );
}

type PainelProps = { titulo?: string; acoes?: ReactNode; children: ReactNode };

/** Bloco interno de um cartão ou diálogo. */
export function Painel({ titulo, acoes, children }: PainelProps) {
  return (
    <section className="rounded-xl border border-border bg-secondary/25 p-4">
      {titulo ? (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <Sobretitulo>{titulo}</Sobretitulo>
          {acoes ? <div className="flex flex-wrap gap-2">{acoes}</div> : null}
        </div>
      ) : null}
      {children}
    </section>
  );
}

export function Aviso({ children, erro }: { children: ReactNode; erro?: boolean }) {
  return (
    <p
      role={erro ? "alert" : "status"}
      className={[
        "m-0 rounded-xl border p-4 text-sm",
        erro ? "border-red-400/40 bg-red-500/10 text-red-200" : "border-border bg-secondary/40 text-muted-foreground",
      ].join(" ")}
    >
      {children}
    </p>
  );
}

export function Dado({ rotulo, children }: { rotulo: string; children: ReactNode }) {
  return (
    <div>
      <span className="text-xs text-muted-foreground">{rotulo}</span>
      <div className="mt-1 break-words text-sm font-semibold leading-6">{children}</div>
    </div>
  );
}
