import { useEffect, useState } from "react";

import { GROUPS, hasAnyGroup } from "@/lib/permissions";
import { listarPendenciasAbertas } from "@/services/agendaApi";
import type { Usuario } from "@/services/authApi";
import { listarChamados } from "@/services/chamadosApi";

import { resolveAgendaAlert, resolveChamadoAlert, type ShellAlertData } from "./shellAlerts";

const INTERVALO_MS = 60_000;

function usePolling(enabled: boolean, login: string, check: (login: string) => Promise<ShellAlertData | null>, onAlert: (alert: ShellAlertData) => void) {
  useEffect(() => {
    if (!enabled || !login) return;
    let cancelled = false;

    async function run() {
      try {
        const alert = await check(login);
        if (!cancelled && alert) onAlert(alert);
      } catch {
        // o aviso é acessório: uma falha aqui não deve atrapalhar a tela
      }
    }

    void run();
    const intervalId = window.setInterval(run, INTERVALO_MS);
    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [enabled, login, check, onAlert]);
}

const checkChamados = async (login: string) => resolveChamadoAlert(login, await listarChamados());
const checkAgenda = async (login: string) => resolveAgendaAlert(login, await listarPendenciasAbertas());

export function useShellAlerts(user: Usuario | null) {
  const [alert, setAlert] = useState<ShellAlertData | null>(null);
  const grupos = user?.grupos ?? [];
  const login = user?.nm_login ?? "";

  usePolling(hasAnyGroup(grupos, GROUPS.chamados), login, checkChamados, setAlert);
  usePolling(hasAnyGroup(grupos, GROUPS.agenda), login, checkAgenda, setAlert);

  return { alert, dismiss: () => setAlert(null) };
}
