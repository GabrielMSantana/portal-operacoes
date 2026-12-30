import { ReactNode } from "react";

import type { StatusVisita } from "@/services/agendaApi";

const CORES_STATUS: Record<StatusVisita, string> = {
  AGENDADA: "border-sky-400/40 bg-sky-500/10 text-sky-300",
  REALIZADA: "border-emerald-400/40 bg-emerald-500/10 text-emerald-300",
  CANCELADA: "border-red-400/40 bg-red-500/10 text-red-300",
  REAGENDADA: "border-amber-400/40 bg-amber-500/10 text-amber-300",
};

const PONTOS_STATUS: Record<StatusVisita, string> = {
  AGENDADA: "bg-sky-400",
  REALIZADA: "bg-emerald-400",
  CANCELADA: "bg-red-400",
  REAGENDADA: "bg-amber-400",
};

const SELO = "inline-block shrink-0 rounded-full border px-2.5 py-1 text-xs font-semibold";

export function SeloStatus({ status }: { status: StatusVisita }) {
  return <span className={`${SELO} ${CORES_STATUS[status]}`}>{status}</span>;
}

export function PontoStatus({ status }: { status: StatusVisita }) {
  return <span className={`h-1.5 w-1.5 rounded-full ${PONTOS_STATUS[status]}`} />;
}

export function SeloPendencia({ aberta = true, children }: { aberta?: boolean; children: ReactNode }) {
  return <span className={`${SELO} ${CORES_STATUS[aberta ? "REAGENDADA" : "REALIZADA"]}`}>{children}</span>;
}

export function SeloDestaque({ children }: { children: ReactNode }) {
  return <span className={`${SELO} border-transparent bg-primary/20 text-primary`}>{children}</span>;
}
