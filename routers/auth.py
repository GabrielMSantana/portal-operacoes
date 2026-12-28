from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status

from src.application.services.auth_service import AuthService
from src.application.services.gestao_usuario_service import GestaoUsuarioService
from src.application.services.recuperacao_senha_service import RecuperacaoSenhaService
from src.infrastructure.dependencies.auth import HostOrigem, UsuarioAtual, get_auth_service
from src.schemas.auth import (
    ChangeEmailRequest,
    ChangeEmailResponse,
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    MensagemResponse,
    PasswordResetConfirmRequest,
    PasswordResetLookupResponse,
    PasswordResetRequest,
    PasswordResetResponse,
    SessionResponse,
    UsuarioAutenticadoResponse,
)

# As respostas da recuperação são constantes de propósito: não revelam se o CPF existe.
MENSAGEM_RECUPERACAO = "Se o CPF estiver cadastrado, enviaremos um token para o e-mail do cadastro."
EMAIL_OCULTO = "e-mail cadastrado"
LOGIN_OCULTO = "oculto por segurança"

router = APIRouter(prefix="/auth", tags=["auth"])


def get_gestao_service(request: Request) -> GestaoUsuarioService:
    return request.app.state.container.gestao_usuarios


def get_recuperacao_service(request: Request) -> RecuperacaoSenhaService:
    return request.app.state.container.recuperacao_senha


Auth = Annotated[AuthService, Depends(get_auth_service)]
Gestao = Annotated[GestaoUsuarioService, Depends(get_gestao_service)]
Recuperacao = Annotated[RecuperacaoSenhaService, Depends(get_recuperacao_service)]


@router.post("/login", summary="Login do portal")
def login(body: LoginRequest, service: Auth, host: HostOrigem) -> LoginResponse:
    token, usuario = service.login(body.username, body.password, host)
    return LoginResponse(
        status="sucesso",
        mensagem="Login realizado com sucesso.",
        token=token,
        usuario=UsuarioAutenticadoResponse.model_validate(usuario),
    )


@router.get("/me", summary="Validação de sessão")
def me(current_user: UsuarioAtual) -> SessionResponse:
    return SessionResponse(status="sucesso", usuario=UsuarioAutenticadoResponse.model_validate(current_user))


@router.post("/logout", summary="Logout do portal")
def logout(current_user: UsuarioAtual, service: Auth) -> MensagemResponse:
    service.logout(current_user)
    return MensagemResponse(status="sucesso", mensagem="Logout realizado com sucesso.")


@router.post("/password-reset", summary="Recuperação de senha", status_code=status.HTTP_200_OK)
def password_reset(
    body: PasswordResetRequest, service: Recuperacao, host: HostOrigem, tarefas: BackgroundTasks
) -> PasswordResetResponse:
    service.registrar_pedido(body.cpf, host)
    tarefas.add_task(service.enviar_token, body.cpf)
    return PasswordResetResponse(status="sucesso", mensagem=MENSAGEM_RECUPERACAO, email_destino=EMAIL_OCULTO)


@router.post("/password-reset/lookup", summary="Consulta de recuperação de senha")
def password_reset_lookup(body: PasswordResetRequest) -> PasswordResetLookupResponse:
    return PasswordResetLookupResponse(
        status="sucesso", mensagem=MENSAGEM_RECUPERACAO, nm_login=LOGIN_OCULTO, email=EMAIL_OCULTO
    )


@router.post("/password-reset/confirm", summary="Confirmação de recuperação de senha")
def password_reset_confirm(body: PasswordResetConfirmRequest, service: Recuperacao) -> MensagemResponse:
    mensagem = service.redefinir_senha_com_token(
        body.cpf, body.token, body.nova_senha, body.confirmacao_nova_senha
    )
    return MensagemResponse(status="sucesso", mensagem=mensagem)


@router.post("/change-password", summary="Alteração de senha")
def change_password(body: ChangePasswordRequest, current_user: UsuarioAtual, service: Gestao) -> MensagemResponse:
    mensagem = service.alterar_senha(current_user.nm_login, body.nova_senha, body.confirmacao_nova_senha)
    return MensagemResponse(status="sucesso", mensagem=mensagem)


@router.post("/change-email", summary="Alteração de e-mail")
def change_email(body: ChangeEmailRequest, current_user: UsuarioAtual, service: Gestao) -> ChangeEmailResponse:
    email = service.alterar_email_proprio(current_user.nm_login, body.email)
    return ChangeEmailResponse(status="sucesso", mensagem="E-mail atualizado com sucesso.", email=email)
