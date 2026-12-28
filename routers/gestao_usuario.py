from typing import Annotated

from fastapi import APIRouter, Depends, Request

from src.application.services.gestao_usuario_service import GestaoUsuarioService
from src.domain.entities.usuario import AuthenticatedUser
from src.infrastructure.dependencies.access_groups import ADMIN_GROUPS
from src.infrastructure.dependencies.auth import require_any_group
from src.schemas.auth import MensagemResponse
from src.schemas.gestao_usuario import (
    AtualizarPermissoesUsuarioRequest,
    GrupoPortalResponse,
    UsuarioPermissaoResponse,
)

admin_user = require_any_group(*ADMIN_GROUPS)

router = APIRouter(prefix="/gestao-usuarios", tags=["gestao-usuarios"], dependencies=[Depends(admin_user)])


def get_service(request: Request) -> GestaoUsuarioService:
    return request.app.state.container.gestao_usuarios


Service = Annotated[GestaoUsuarioService, Depends(get_service)]


@router.get("/grupos", summary="Listagem de grupos do portal")
def listar_grupos(service: Service) -> list[GrupoPortalResponse]:
    return [GrupoPortalResponse.model_validate(grupo) for grupo in service.listar_grupos()]


@router.get("/usuarios/permissoes", summary="Listagem de permissões por usuário")
def listar_usuarios_permissoes(service: Service) -> list[UsuarioPermissaoResponse]:
    return [UsuarioPermissaoResponse.model_validate(usuario) for usuario in service.listar_usuarios_permissoes()]


@router.put("/usuarios/{id_usuario}/permissoes", summary="Atualização de permissões de usuário")
def atualizar_permissoes_usuario(
    id_usuario: int,
    body: AtualizarPermissoesUsuarioRequest,
    service: Service,
    current_user: Annotated[AuthenticatedUser, Depends(admin_user)],
) -> MensagemResponse:
    mensagem = service.atualizar_acessos_colaborador(
        current_user, id_usuario, body.email_usuario, body.permissoes_usuario
    )
    return MensagemResponse(status="sucesso", mensagem=mensagem)
