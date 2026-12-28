import mimetypes
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile, status

from src.application.services.arquivos_service import ArquivosService
from src.infrastructure.dependencies.access_groups import FILES_GROUPS
from src.infrastructure.dependencies.auth import HostOrigem, UsuarioAtual, require_any_group
from src.infrastructure.dependencies.uploads import ler_uploads
from src.schemas.arquivos import (
    ListaArquivosCompartilhadosResponse,
    NavegacaoArquivosResponse,
    UploadArquivosCompartilhadosResponse,
)
from src.shared.tipos_arquivo import cabecalho_download

LIMITE_ARQUIVO_MB = 50

router = APIRouter(
    prefix="/arquivos",
    tags=["arquivos"],
    dependencies=[Depends(require_any_group(*FILES_GROUPS))],
)


def get_service(request: Request) -> ArquivosService:
    return request.app.state.container.arquivos


Service = Annotated[ArquivosService, Depends(get_service)]


@router.get("", summary="Consulta de arquivos", response_model=ListaArquivosCompartilhadosResponse)
def listar_arquivos(service: Service, caminho: str = "") -> object:
    return service.listar_arquivos(caminho)


@router.get("/navegar", summary="Navegação de arquivos", response_model=NavegacaoArquivosResponse)
def navegar_arquivos(service: Service, caminho: str = "") -> object:
    return service.navegar(caminho)


@router.post(
    "/upload",
    summary="Upload de arquivos",
    response_model=UploadArquivosCompartilhadosResponse,
    status_code=status.HTTP_201_CREATED,
)
def carregar_arquivos(
    service: Service,
    current_user: UsuarioAtual,
    host: HostOrigem,
    arquivos: Annotated[list[UploadFile], File()],
    pasta_destino: Annotated[str, Form()] = "",
) -> object:
    recebidos = ler_uploads(arquivos, LIMITE_ARQUIVO_MB, service.MAXIMO_ARQUIVOS)
    return service.carregar_arquivos(recebidos, pasta_destino, current_user, host)


@router.get("/download", summary="Download de arquivo", response_class=Response)
def baixar_arquivo(service: Service, current_user: UsuarioAtual, host: HostOrigem, caminho_arquivo: str) -> Response:
    nome, conteudo = service.baixar_arquivo(caminho_arquivo, current_user, host)
    return Response(
        content=conteudo,
        media_type=mimetypes.guess_type(nome)[0] or "application/octet-stream",
        headers={"Content-Disposition": cabecalho_download(nome)},
    )
