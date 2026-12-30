import { useCallback, useEffect, useState } from "react";

import { toDateInput } from "@/lib/dates";
import { consultarEmailDashboard, listarEmailFiltros, type EmailDashboard, type EmailFiltros } from "@/services/emailsApi";
import { getApiError } from "@/services/httpClient";

export type EmailFeedback = { type: "success" | "danger"; message: string };

function buildDefaultParams() {
  const hoje = toDateInput();
  return new URLSearchParams({ inicio: hoje, fim: hoje });
}

export function useEmailDashboard() {
  const [filtros, setFiltros] = useState<EmailFiltros | null>(null);
  const [dashboard, setDashboard] = useState<EmailDashboard | null>(null);
  const [params, setParams] = useState(buildDefaultParams);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState<EmailFeedback | null>(null);

  const load = useCallback(async (nextParams: URLSearchParams, notify: boolean) => {
    setLoading(true);
    setError("");
    setFeedback(null);
    try {
      setDashboard(await consultarEmailDashboard(nextParams));
      setParams(nextParams);
      if (notify) setFeedback({ type: "success", message: "Consulta do painel concluída com sucesso." });
    } catch (requestError) {
      const message = getApiError(requestError, "Falha ao carregar o painel de e-mails.");
      setError(message);
      setFeedback({ type: "danger", message });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(buildDefaultParams(), false);
    listarEmailFiltros()
      .then(setFiltros)
      .catch((requestError: unknown) =>
        setFeedback({ type: "danger", message: getApiError(requestError, "Falha ao carregar os filtros.") }),
      );
  }, [load]);

  return { filtros, dashboard, params, loading, error, feedback, setFeedback, load };
}
