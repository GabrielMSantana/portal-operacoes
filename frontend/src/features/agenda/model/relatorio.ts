import type { Visita } from "@/services/agendaApi";

import { contarCarteiras, STATUS_VISITA, temPendenciaAberta, type FiltrosVisita } from "./visita";

export type LinhaCarteira = { carteira: string; visitas: number; realizadas: number; pendencias: number };

export function validarPeriodo({ inicio, fim }: Pick<FiltrosVisita, "inicio" | "fim">) {
  if (!inicio || !fim) return "Informe a data inicial e a data final para exportar.";
  if (inicio > fim) return "A data inicial precisa ser menor ou igual à data final.";
  return "";
}

export function resumirPorCarteira(visitas: Visita[]): LinhaCarteira[] {
  const grupos = new Map<string, LinhaCarteira>();
  for (const visita of visitas) {
    const carteira = visita.carteira.trim() || "Sem carteira";
    const atual = grupos.get(carteira) ?? { carteira, visitas: 0, realizadas: 0, pendencias: 0 };
    grupos.set(carteira, {
      carteira,
      visitas: atual.visitas + 1,
      realizadas: atual.realizadas + (visita.status_visita === "REALIZADA" ? 1 : 0),
      pendencias: atual.pendencias + visita.pendencias.length,
    });
  }
  return [...grupos.values()].sort((a, b) => b.visitas - a.visitas || a.carteira.localeCompare(b.carteira));
}

export function resumirVisitas(visitas: Visita[]) {
  const totalPor = (status: string) => visitas.filter((visita) => visita.status_visita === status).length;
  const realizadas = totalPor("REALIZADA");
  return {
    total: visitas.length,
    carteiras: contarCarteiras(visitas),
    realizadas,
    taxaRealizacao: visitas.length ? Math.round((realizadas / visitas.length) * 100) : 0,
    comPendencia: visitas.filter(temPendenciaAberta).length,
    pendencias: visitas.reduce((total, visita) => total + visita.pendencias.length, 0),
    porStatus: STATUS_VISITA.map((status) => ({ status, total: totalPor(status) })).filter((item) => item.total),
    porCarteira: resumirPorCarteira(visitas),
  };
}
