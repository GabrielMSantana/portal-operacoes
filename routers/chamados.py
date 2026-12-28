from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile, status

from src.application.services.catalogo_service import CatalogoService
from src.application.services.chamados_service import ChamadosService
from src.domain.evidencia import MAXIMO_ARQUIVOS, TAMANHO_MAXIMO
from src.infrastructure.dependencies.access_groups import ADMIN_GROUPS, USERS_GROUPS
from src.infrastructure.dependencies.auth import UsuarioAtual, require_any_group
from src.infrastructure.dependencies.uploads import ler_uploads
from src.schemas.chamados import (
    AreaRequest,
    AreaResponse,
    AtualizarAreaRequest,
    AtualizarChamadoRequest,
    AtualizarPlataformaRequest,
    AtualizarTipoSolicitacaoRequest,
    ChamadoResponse,
    ListaAreasResponse,
    ListaChamadosResponse,
    ListaPlataformasResponse,
    ListaTiposSolicitacaoResponse,
    PlataformaRequest,
    PlataformaResponse,
    TipoSolicitacaoRequest,
    TipoSolicitacaoResponse,
)
from src.shared.tipos_arquivo import cabecalho_download, pode_abrir_no_navegador, tipo_conteudo

router = APIRouter(
    prefix="/chamados",
    tags=["chamados"],
    dependencies=[Depends(require_any_group(*USERS_GROUPS))],
)
# Qualquer usuário consulta os catálogos; só administradores alteram.
SO_ADMIN = [Depends(require_any_group(*ADMIN_GROUPS))]


def get_chamados(request: Request) -> ChamadosService:
    return request.app.state.container.chamados


def get_areas(request: Request) -> CatalogoService:
    return request.app.state.container.areas


def get_plataformas(request: Request) -> CatalogoService:
    return request.app.state.container.plataformas


def get_tipos_solicitacao(request: Request) -> CatalogoService:
    return request.app.state.container.tipos_solicitacao


Chamados = Annotated[ChamadosService, Depends(get_chamados)]
Areas = Annotated[CatalogoService, Depends(get_areas)]
Plataformas = Annotated[CatalogoService, Depends(get_plataformas)]
TiposSolicitacao = Annotated[CatalogoService, Depends(get_tipos_solicitacao)]


@router.get("", summary="Listagem de chamados")
def listar_chamados(service: Chamados, current_user: UsuarioAtual) -> ListaChamadosResponse:
    return ListaChamadosResponse(**service.listar_chamados(current_user))


@router.get("/areas", summary="Listagem de áreas")
def listar_areas(service: Areas) -> ListaAreasResponse:
    itens = service.listar()
    return ListaAreasResponse(itens=itens, total=len(itens))


@router.get("/areas/{area_id}", summary="Detalhe de área")
def buscar_area(area_id: int, service: Areas) -> AreaResponse:
    return AreaResponse(**service.buscar(area_id))


@router.post("/areas", summary="Criação de área", status_code=status.HTTP_201_CREATED, dependencies=SO_ADMIN)
def criar_area(body: AreaRequest, service: Areas) -> AreaResponse:
    return AreaResponse(**service.criar(body.model_dump()))


@router.patch("/areas/{area_id}", summary="Atualização de área", dependencies=SO_ADMIN)
def atualizar_area(area_id: int, body: AtualizarAreaRequest, service: Areas) -> AreaResponse:
    return AreaResponse(**service.atualizar(area_id, body.model_dump(exclude_unset=True)))


@router.delete(
    "/areas/{area_id}", summary="Exclusão de área", status_code=status.HTTP_204_NO_CONTENT, dependencies=SO_ADMIN
)
def excluir_area(area_id: int, service: Areas) -> None:
    service.excluir(area_id)


@router.get("/plataformas", summary="Listagem de plataformas")
def listar_plataformas(service: Plataformas) -> ListaPlataformasResponse:
    itens = service.listar()
    return ListaPlataformasResponse(itens=itens, total=len(itens))


@router.get("/plataformas/{plataforma_id}", summary="Detalhe de plataforma")
def buscar_plataforma(plataforma_id: int, service: Plataformas) -> PlataformaResponse:
    return PlataformaResponse(**service.buscar(plataforma_id))


@router.post(
    "/plataformas", summary="Criação de plataforma", status_code=status.HTTP_201_CREATED, dependencies=SO_ADMIN
)
def criar_plataforma(body: PlataformaRequest, service: Plataformas) -> PlataformaResponse:
    return PlataformaResponse(**service.criar(body.model_dump()))


@router.patch("/plataformas/{plataforma_id}", summary="Atualização de plataforma", dependencies=SO_ADMIN)
def atualizar_plataforma(
    plataforma_id: int, body: AtualizarPlataformaRequest, service: Plataformas
) -> PlataformaResponse:
    return PlataformaResponse(**service.atualizar(plataforma_id, body.model_dump(exclude_unset=True)))


@router.delete(
    "/plataformas/{plataforma_id}",
    summary="Exclusão de plataforma",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=SO_ADMIN,
)
def excluir_plataforma(plataforma_id: int, service: Plataformas) -> None:
    service.excluir(plataforma_id)


@router.get("/tipos-solicitacao", summary="Listagem de tipos de solicitação")
def listar_tipos_solicitacao(service: TiposSolicitacao) -> ListaTiposSolicitacaoResponse:
    itens = service.listar()
    return ListaTiposSolicitacaoResponse(itens=itens, total=len(itens))


@router.get("/tipos-solicitacao/{tipo_solicitacao_id}", summary="Detalhe de tipo de solicitação")
def buscar_tipo_solicitacao(tipo_solicitacao_id: int, service: TiposSolicitacao) -> TipoSolicitacaoResponse:
    return TipoSolicitacaoResponse(**service.buscar(tipo_solicitacao_id))


@router.post(
    "/tipos-solicitacao",
    summary="Criação de tipo de solicitação",
    status_code=status.HTTP_201_CREATED,
    dependencies=SO_ADMIN,
)
def criar_tipo_solicitacao(body: TipoSolicitacaoRequest, service: TiposSolicitacao) -> TipoSolicitacaoResponse:
    return TipoSolicitacaoResponse(**service.criar(body.model_dump()))


@router.patch(
    "/tipos-solicitacao/{tipo_solicitacao_id}",
    summary="Atualização de tipo de solicitação",
    dependencies=SO_ADMIN,
)
def atualizar_tipo_solicitacao(
    tipo_solicitacao_id: int, body: AtualizarTipoSolicitacaoRequest, service: TiposSolicitacao
) -> TipoSolicitacaoResponse:
    return TipoSolicitacaoResponse(**service.atualizar(tipo_solicitacao_id, body.model_dump(exclude_unset=True)))


@router.delete(
    "/tipos-solicitacao/{tipo_solicitacao_id}",
    summary="Exclusão de tipo de solicitação",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=SO_ADMIN,
)
def excluir_tipo_solicitacao(tipo_solicitacao_id: int, service: TiposSolicitacao) -> None:
    service.excluir(tipo_solicitacao_id)


@router.post("", summary="Criação de chamado", status_code=status.HTTP_201_CREATED)
def criar_chamado(
    service: Chamados,
    current_user: UsuarioAtual,
    titulo: Annotated[str, Form()],
    descricao: Annotated[str, Form()],
    tipo_solicitacao: Annotated[str, Form()],
    prioridade: Annotated[str, Form()] = "medium",
    evidencia: Annotated[list[UploadFile] | None, File()] = None,
) -> ChamadoResponse:
    arquivos = ler_uploads(evidencia, limite_mb=TAMANHO_MAXIMO // (1024 * 1024), maximo=MAXIMO_ARQUIVOS)
    return ChamadoResponse(
        **service.criar_chamado(current_user, titulo, descricao, tipo_solicitacao, prioridade, arquivos)
    )


@router.patch("/{chamado_id}", summary="Atualização de chamado")
def atualizar_chamado(
    chamado_id: int, body: AtualizarChamadoRequest, service: Chamados, current_user: UsuarioAtual
) -> ChamadoResponse:
    return ChamadoResponse(
        **service.atualizar_chamado(chamado_id, current_user, body.model_dump(exclude_unset=True))
    )


@router.delete("/{chamado_id}", summary="Exclusão de chamado", status_code=status.HTTP_204_NO_CONTENT)
def excluir_chamado(chamado_id: int, service: Chamados, current_user: UsuarioAtual) -> None:
    service.excluir_chamado(chamado_id, current_user)


@router.get("/{chamado_id}/evidencia", summary="Download de evidência de chamado")
def obter_evidencia(chamado_id: int, service: Chamados, current_user: UsuarioAtual) -> Response:
    nome, conteudo = service.buscar_evidencia(chamado_id, current_user)
    embutido = pode_abrir_no_navegador(nome, conteudo)
    return Response(
        content=conteudo,
        media_type=tipo_conteudo(nome),
        headers={"Content-Disposition": cabecalho_download(nome, embutido)},
    )
