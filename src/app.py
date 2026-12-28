import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from routers import agenda, arquivos, auth, chamados, emails, gestao_usuario
from src.application.services.sincronizacao_usuarios_service import SincronizacaoUsuariosService
from src.bootstrap import Container
from src.config.settings import ConfigApi
from src.infrastructure.middleware.logging import LoggingMiddleware
from src.infrastructure.middleware.seguranca import CabecalhosSegurancaMiddleware, LimiteDeclaradoMiddleware
from src.shared.handlers import register_exception_handlers

logger = logging.getLogger("portal")

NOME_APLICACAO = "portal-operacoes"


def criar_app(container: Container, config: ConfigApi, minutos_sincronizacao: int = 0) -> FastAPI:
    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        if not minutos_sincronizacao:
            yield
            return
        tarefa = asyncio.create_task(_sincronizar_periodicamente(container.sincronizacao, minutos_sincronizacao))
        try:
            yield
        finally:
            tarefa.cancel()
            with suppress(asyncio.CancelledError):
                await tarefa

    app = FastAPI(
        title="Portal de Operações",
        lifespan=ciclo_de_vida,
        docs_url="/api/docs" if config.docs_ativas else None,
        openapi_url="/api/openapi.json" if config.docs_ativas else None,
        redoc_url=None,
    )
    app.state.container = container
    register_exception_handlers(app)

    limite_bytes = config.limite_requisicao_mb * 1024 * 1024
    # O último adicionado é o primeiro a executar.
    app.add_middleware(LimiteDeclaradoMiddleware, limite_bytes=limite_bytes)
    if config.origens_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(config.origens_cors),
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
            expose_headers=["Content-Disposition", "Retry-After"],
        )
    app.add_middleware(CabecalhosSegurancaMiddleware)
    app.add_middleware(LoggingMiddleware)

    app.include_router(_montar_api(limite_bytes))
    _servir_frontend(app, Path(config.pasta_frontend))
    return app


def _montar_api(limite_bytes: int) -> APIRouter:
    api = APIRouter(prefix="/api", max_body_size=limite_bytes)

    @api.get("/status", tags=["status"], summary="Situação da API")
    def status() -> dict[str, str]:
        return {"status": "online", "aplicacao": NOME_APLICACAO}

    for modulo in (auth, gestao_usuario, chamados, agenda, arquivos, emails):
        api.include_router(modulo.router)
    return api


def _servir_frontend(app: FastAPI, pasta: Path) -> None:
    """Entrega o build do React, se existir. Rotas da tela (ex.: /chamados) devolvem o index.html."""
    raiz = pasta.resolve()

    @app.get("/{caminho:path}", include_in_schema=False)
    def frontend(caminho: str) -> FileResponse:
        if caminho == "api" or caminho.startswith("api/"):
            raise HTTPException(status_code=404)
        arquivo = (raiz / caminho).resolve()
        if arquivo.is_relative_to(raiz) and arquivo.is_file():
            return FileResponse(arquivo)
        if Path(caminho).suffix or not (raiz / "index.html").is_file():
            raise HTTPException(status_code=404)
        return FileResponse(raiz / "index.html")


async def _sincronizar_periodicamente(service: SincronizacaoUsuariosService, minutos: int) -> None:
    while True:
        try:
            await asyncio.to_thread(service.sincronizar)
        except Exception:
            logger.exception("Falha na sincronização de usuários. Nova tentativa em %s minutos.", minutos)
        await asyncio.sleep(minutos * 60)
