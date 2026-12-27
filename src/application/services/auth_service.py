from datetime import timedelta
from secrets import token_urlsafe
from typing import Any

from src.application.ports.usuarios import EmissorToken, LimitadorTentativas, ProtetorSenha, SessaoRepository
from src.domain.entities.usuario import AuthenticatedUser
from src.shared.exception import PortalException
from src.shared.tempo import Relogio


class AuthService:
    def __init__(
        self,
        repository: SessaoRepository,
        token_service: EmissorToken,
        senhas: ProtetorSenha,
        limitador: LimitadorTentativas,
        relogio: Relogio,
        minutos_inatividade: int,
    ) -> None:
        self.repository = repository
        self.token_service = token_service
        self.senhas = senhas
        self.limitador = limitador
        self.relogio = relogio
        self.inatividade = timedelta(minutes=minutos_inatividade)
        # Conferido quando o login não existe, para a resposta demorar o mesmo tempo.
        self._hash_ficticio = senhas.gerar_hash(token_urlsafe(16))

    def login(self, username: str, password: str, host: str) -> tuple[str, AuthenticatedUser]:
        login = username.strip().upper()
        chave_limite = f"{login}|{host}"
        self.limitador.verificar(chave_limite)

        usuario = self.repository.buscar_usuario_ativo(login)
        senha_confere = self.senhas.conferir(password, usuario["senha_hash"] if usuario else self._hash_ficticio)
        if not usuario or not senha_confere:
            self.limitador.registrar(chave_limite)
            raise PortalException("Usuário ou senha inválidos.", status_code=401)

        self.limitador.limpar(chave_limite)
        session_key = token_urlsafe(24)
        self.repository.abrir_sessao(login, session_key, self.relogio())
        token = self.token_service.criar({"nm_login": login, "host": host, "session_key": session_key})
        return token, self._montar_usuario(usuario, host, session_key)

    def logout(self, current_user: AuthenticatedUser) -> None:
        self.repository.encerrar_sessao(current_user.nm_login, current_user.session_key)

    def authenticate_token(self, token: str) -> AuthenticatedUser:
        payload = self.token_service.ler(token)
        login = str(payload["nm_login"])
        session_key = str(payload["session_key"])
        self._assert_sessao_ativa(login, session_key)

        # Usuário e grupos são relidos a cada requisição: tirar um acesso vale na hora, sem esperar o token vencer.
        usuario = self.repository.buscar_usuario_ativo(login)
        if not usuario:
            raise PortalException("Sessão inválida. Usuário não encontrado.", status_code=401)
        return self._montar_usuario(usuario, str(payload.get("host") or "unknown"), session_key)

    def _assert_sessao_ativa(self, login: str, session_key: str) -> None:
        ultimo_acesso = self.repository.buscar_ultimo_acesso(login, session_key)
        if ultimo_acesso is None:
            raise PortalException("Sessão inválida. Faça login novamente.", status_code=401)
        agora = self.relogio()
        if agora - ultimo_acesso > self.inatividade:
            self.repository.encerrar_sessao(login, session_key)
            raise PortalException("Sessão expirada por inatividade. Faça login novamente.", status_code=401)
        self.repository.registrar_acesso(login, session_key, agora)

    def _montar_usuario(self, linha: dict[str, Any], host: str, session_key: str) -> AuthenticatedUser:
        return AuthenticatedUser(
            nm_login=linha["nm_login"],
            nm_colaborador=linha["nm_colaborador"],
            nu_cpf_colaborador=linha["nu_cpf_colaborador"],
            nm_funcao=linha["nm_funcao"],
            desc_funcao=linha["desc_funcao"],
            centro_custo=linha["centro_custo"],
            email=linha["email"],
            status=int(linha["status"]),
            grupos=self.repository.listar_grupos(linha["nm_login"]),
            host=host,
            session_key=session_key,
        )
