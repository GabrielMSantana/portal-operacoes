type AbasProps<T extends string> = {
  rotulo: string;
  abas: ReadonlyArray<{ id: T; label: string }>;
  ativa: T;
  onChange: (id: T) => void;
};

export default function Abas<T extends string>({ rotulo, abas, ativa, onChange }: AbasProps<T>) {
  return (
    <div role="group" aria-label={rotulo} className="flex flex-wrap gap-2 rounded-xl border border-border bg-card/70 p-1.5">
      {abas.map((aba) => (
        <button
          key={aba.id}
          type="button"
          aria-pressed={aba.id === ativa}
          onClick={() => onChange(aba.id)}
          className={[
            "agenda-pressable flex-1 cursor-pointer rounded-lg border px-3 py-2.5 text-sm font-semibold",
            aba.id === ativa
              ? "border-primary bg-accent text-white"
              : "border-transparent bg-secondary/35 text-muted-foreground hover:bg-muted hover:text-foreground",
          ].join(" ")}
        >
          {aba.label}
        </button>
      ))}
    </div>
  );
}
