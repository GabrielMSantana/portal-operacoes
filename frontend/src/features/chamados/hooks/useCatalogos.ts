import { useCallback, useEffect, useState } from "react";

import { useToast } from "@/contexts/ToastContext";
import {
  criarPlataforma,
  listarAreas,
  listarPlataformas,
  listarTiposSolicitacao,
  type DemandaArea,
  type DemandaPlataforma,
  type DemandaTipoSolicitacao,
} from "@/services/chamadosApi";
import { getApiError } from "@/services/httpClient";

type Catalogos = {
  areas: DemandaArea[];
  tipos: DemandaTipoSolicitacao[];
  plataformas: DemandaPlataforma[];
};

const VAZIO: Catalogos = { areas: [], tipos: [], plataformas: [] };

export function useCatalogos() {
  const toast = useToast();
  const [catalogos, setCatalogos] = useState(VAZIO);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([listarAreas(), listarTiposSolicitacao(), listarPlataformas()])
      .then(([areas, tipos, plataformas]) => setCatalogos({ areas, tipos, plataformas }))
      .catch((error: unknown) =>
        toast.error(
          "Falha ao carregar cadastros",
          getApiError(error, "Não foi possível carregar os cadastros do chamado."),
        ),
      )
      .finally(() => setLoading(false));
  }, [toast]);

  const adicionarPlataforma = useCallback(
    async (nome: string) => {
      try {
        const criada = await criarPlataforma(nome);
        setCatalogos((current) => ({
          ...current,
          plataformas: [...current.plataformas, criada].sort((first, second) =>
            first.nm_plataforma.localeCompare(second.nm_plataforma, "pt-BR"),
          ),
        }));
        toast.success("Plataforma criada", `${criada.nm_plataforma} foi adicionada ao cadastro.`);
        return criada.nm_plataforma;
      } catch (error) {
        toast.error("Falha ao criar plataforma", getApiError(error, "Não foi possível criar a plataforma."));
        return null;
      }
    },
    [toast],
  );

  return { ...catalogos, loading, adicionarPlataforma };
}

export type CatalogosState = ReturnType<typeof useCatalogos>;
