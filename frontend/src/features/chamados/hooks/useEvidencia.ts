import { useEffect, useState } from "react";

import { useToast } from "@/contexts/ToastContext";
import { baixarEvidencia } from "@/services/chamadosApi";
import { getApiError } from "@/services/httpClient";

/** Baixa o anexo com o token da sessão e devolve uma URL local, liberada ao sair da tela. */
export function useEvidencia(chamadoId: number, possuiEvidencia: boolean) {
  const toast = useToast();
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(possuiEvidencia);

  useEffect(() => {
    if (!possuiEvidencia) return;
    let cancelled = false;
    let objectUrl = "";

    setLoading(true);
    setUrl("");
    baixarEvidencia(chamadoId)
      .then((blob) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch((error: unknown) => {
        if (!cancelled) toast.error("Falha na evidência", getApiError(error, "Não foi possível carregar a evidência."));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [chamadoId, possuiEvidencia, toast]);

  return { url, loading };
}
