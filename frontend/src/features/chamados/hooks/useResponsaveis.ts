import { useEffect, useState } from "react";

import { useToast } from "@/contexts/ToastContext";
import { GROUPS, hasAnyGroup } from "@/lib/permissions";
import { getApiError } from "@/services/httpClient";
import { listarUsuariosPermissoes, type UsuarioPermissao } from "@/services/usuariosApi";

/** Usuários ativos dos grupos que atendem chamados. */
export function useResponsaveis() {
  const toast = useToast();
  const [responsaveis, setResponsaveis] = useState<UsuarioPermissao[]>([]);

  useEffect(() => {
    listarUsuariosPermissoes()
      .then((usuarios) =>
        setResponsaveis(
          usuarios
            .filter((item) => item.status === "ATIVO" && hasAnyGroup(item.grupos, GROUPS.admin))
            .sort((first, second) => first.nm_colaborador.localeCompare(second.nm_colaborador, "pt-BR")),
        ),
      )
      .catch((error: unknown) =>
        toast.error("Falha ao carregar equipe", getApiError(error, "Não foi possível carregar a equipe de atendimento.")),
      );
  }, [toast]);

  return responsaveis;
}
