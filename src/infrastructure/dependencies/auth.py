from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.application.services.auth_service import AuthService
from src.domain.entities.usuario import AuthenticatedUser
from src.shared.exception import PortalException

security = HTTPBearer(auto_error=False)


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.container.auth


def get_host(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def get_current_user(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> AuthenticatedUser:
    if not credentials:
        raise PortalException("Autenticação obrigatória.", status_code=401)
    return auth_service.authenticate_token(credentials.credentials)


UsuarioAtual = Annotated[AuthenticatedUser, Depends(get_current_user)]
HostOrigem = Annotated[str, Depends(get_host)]


def require_any_group(*allowed_groups: str) -> Callable[[AuthenticatedUser], AuthenticatedUser]:
    def dependency(current_user: UsuarioAtual) -> AuthenticatedUser:
        if not any(group in current_user.grupos for group in allowed_groups):
            raise PortalException("Usuário sem permissão para acessar este módulo.", status_code=403)
        return current_user

    return dependency
