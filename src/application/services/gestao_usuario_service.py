from typing import Any

from src.application.ports.usuarios import GestaoUsuarioRepository, ProtetorSenha
from src.domain.entities.usuario import AuthenticatedUser, GrupoPortal, UsuarioPortal
from src.domain.senha import validar_nova_senha
from src.domain.status_usuario import descrever_status
from src.shared.exception import NaoEncontradoException, PortalException
from src.shared.tempo import Relogio


class GestaoUsuarioService:
    def __init__(
        self,
        repository: GestaoUsuarioRepository,
        senhas: ProtetorSenha,
        relogio: Relogio,
        dominios_email: tuple[str, ...],
    ) -> None:
        self.repository = repository
        self.senhas = senhas
        self.relogio = relogio
        self.dominios_email = frozenset(dominios_email)

    def alterar_senha(self, login: str, nova_senha: str, confirmacao_nova_senha: str) -> str:
        validar_nova_senha(nova_senha, confirmacao_nova_senha)
        usuario = self._buscar_por_login(login)
        self.repository.atualizar_senha(usuario["id"], self.senhas.gerar_hash(nova_senha), self.relogio())
        return "Senha atualizada com sucesso."

    def alterar_email_proprio(self, login: str, email: str) -> str:
        """Devolve o e-mail normalizado que ficou gravado."""
        usuario = self._buscar_por_login(login)
        return self._trocar_email(usuario, email, login)

    def listar_grupos(self) -> list[GrupoPortal]:
        return [GrupoPortal(**linha) for linha in self.repository.listar_grupos()]

    def listar_usuarios_permissoes(self) -> list[UsuarioPortal]:
        usuarios: dict[int, UsuarioPortal] = {}
        for linha in self.repository.listar_usuarios_com_grupos():
            grupo = linha.pop("nm_grupo")
            linha["status"] = descrever_status(int(linha["status"]))
            usuario = usuarios.setdefault(linha["id_usuario"], UsuarioPortal(**linha))
            if grupo:
                usuario.grupos.append(grupo)
        return list(usuarios.values())

    def atualizar_acessos_colaborador(
        self,
        usuario_autenticado: AuthenticatedUser,
        id_usuario: int,
        email_usuario: str,
        permissoes_usuario: list[str],
    ) -> str:
        usuario = self.repository.buscar_por_id(id_usuario)
        if not usuario:
            raise NaoEncontradoException("Usuário não localizado para atualização.")

        grupos_novos = self._validar_grupos(permissoes_usuario)
        if email_usuario.strip().lower() != str(usuario["email"] or "").strip().lower():
            self._trocar_email(usuario, email_usuario, usuario_autenticado.nm_login)

        grupos_atuais = sorted(self.repository.listar_grupos_usuario(id_usuario))
        if grupos_atuais != grupos_novos:
            self.repository.substituir_grupos(
                id_usuario,
                grupos_novos,
                f"GRUPO ALTERADO ({', '.join(grupos_atuais)} >>> {', '.join(grupos_novos)})",
                usuario_autenticado.nm_login,
                self.relogio(),
            )
        return "Perfil atualizado com sucesso."

    def _buscar_por_login(self, login: str) -> dict[str, Any]:
        usuario = self.repository.buscar_por_login(login)
        if not usuario:
            raise NaoEncontradoException("Falha ao localizar usuário.")
        return usuario

    def _validar_grupos(self, grupos: list[str]) -> list[str]:
        informados = sorted({grupo.strip().upper() for grupo in grupos if grupo.strip()})
        existentes = {linha["nm_grupo"] for linha in self.repository.listar_grupos()}
        desconhecidos = [grupo for grupo in informados if grupo not in existentes]
        if desconhecidos:
            raise PortalException(f"Grupo não cadastrado: {', '.join(desconhecidos)}.")
        return informados

    def _trocar_email(self, usuario: dict[str, Any], email: str, login_autor: str) -> str:
        email_novo = self._normalizar_email(email)
        email_atual = str(usuario["email"] or "").strip().lower()
        if email_novo == email_atual:
            return email_novo
        if any(outro["id"] != usuario["id"] for outro in self.repository.buscar_por_email(email_novo)):
            raise PortalException("Este e-mail já está vinculado a outro usuário.")
        self.repository.atualizar_email(
            usuario["id"], email_novo, f"E-MAIL ALTERADO ({email_atual} >>> {email_novo})", login_autor, self.relogio()
        )
        return email_novo

    def _normalizar_email(self, email: str) -> str:
        email_limpo = email.strip().lower()
        usuario, separador, dominio = email_limpo.partition("@")
        if not usuario or not separador or any(char.isspace() or char in ",;<>\"" for char in email_limpo):
            raise PortalException("Informe um e-mail válido.")
        if dominio not in self.dominios_email:
            raise PortalException("Informe um e-mail corporativo da empresa.")
        return email_limpo
