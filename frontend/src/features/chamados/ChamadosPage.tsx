import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import ChamadosHero from "./components/ChamadosHero";
import ChamadosLista from "./components/ChamadosLista";
import DetalheChamado from "./components/DetalheChamado";
import NovoChamadoModal from "./components/NovoChamadoModal";
import { useCatalogos } from "./hooks/useCatalogos";
import { useChamados } from "./hooks/useChamados";

type FocusState = { focusChamadoId?: number; openDetail?: boolean } | null;

export default function ChamadosPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const state = useChamados();
  const catalogos = useCatalogos();
  const [criando, setCriando] = useState(false);
  const [detalheId, setDetalheId] = useState<number | null>(null);
  const detalhe = state.todos.find((item) => item.id === detalheId);
  const { setFocoId, recarregar } = state;

  function abrir(chamadoId: number) {
    setFocoId(chamadoId);
    setDetalheId(chamadoId);
  }

  // O aviso do cabeçalho chega aqui apontando o chamado que deve abrir.
  useEffect(() => {
    const focus = location.state as FocusState;
    if (!focus?.focusChamadoId || !focus.openDetail) return;
    setFocoId(focus.focusChamadoId);
    setDetalheId(focus.focusChamadoId);
    void recarregar();
    navigate(location.pathname, { replace: true, state: null });
  }, [location.pathname, location.state, navigate, setFocoId, recarregar]);

  return (
    <div className="stack-md">
      <ChamadosHero state={state} onOpen={abrir} />

      {state.carregado ? (
        <ChamadosLista state={state} onOpen={abrir} onCreate={() => setCriando(true)} />
      ) : state.loading ? (
        <div className="page-loader" role="status">
          Carregando chamados...
        </div>
      ) : (
        <div className="alert alert--danger">{state.error}</div>
      )}

      {criando ? (
        <NovoChamadoModal
          catalogos={catalogos}
          onClose={() => setCriando(false)}
          onCreated={(chamado) => {
            setCriando(false);
            setFocoId(chamado.id);
            void recarregar();
          }}
        />
      ) : null}

      {detalhe ? (
        <DetalheChamado
          key={detalhe.id}
          chamado={detalhe}
          visao={state.visao}
          catalogos={catalogos}
          onClose={() => setDetalheId(null)}
          onUpdated={state.substituir}
          onDeleted={(chamadoId) => {
            setDetalheId(null);
            state.remover(chamadoId);
          }}
        />
      ) : null}
    </div>
  );
}
