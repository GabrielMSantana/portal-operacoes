import { ButtonHTMLAttributes } from "react";

const VARIANTES = {
  primario: "border-transparent bg-accent text-white hover:shadow-lg hover:shadow-primary/20",
  contorno: "border-primary/40 bg-primary/10 text-primary hover:bg-primary/20",
  neutro: "border-border bg-secondary text-foreground hover:bg-muted",
  perigo: "border-red-400/40 bg-red-500/10 text-red-300 hover:bg-red-500/20",
  sucesso: "border-emerald-400/40 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20",
};

type BotaoProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: keyof typeof VARIANTES;
  pequeno?: boolean;
};

export default function Botao({ variante = "neutro", pequeno, className = "", ...props }: BotaoProps) {
  return (
    <button
      type="button"
      className={[
        "agenda-pressable cursor-pointer rounded-md border font-semibold disabled:cursor-not-allowed disabled:opacity-60",
        pequeno ? "px-3 py-1.5 text-xs" : "px-4 py-2.5 text-sm",
        VARIANTES[variante],
        className,
      ].join(" ")}
      {...props}
    />
  );
}
