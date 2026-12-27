from contextlib import AbstractContextManager
from datetime import datetime
from typing import Any, Protocol

from src.domain.entities.colaborador_ativo import ColaboradorAtivo

Linha = dict[str, Any]


class SessaoRepository(Protocol):
    def buscar_usuario_ativo(self, login: str) -> Linha | None: ...

    def listar_grupos(self, login: str) -> list[str]: ...

    def abrir_sessao(self, login: str, chave: str, agora: datetime) -> None:
        """Substitui qualquer sessão anterior do mesmo login."""

    def buscar_ultimo_acesso(self, login: str, chave: str) -> datetime | None: ...

    def registrar_acesso(self, login: str, chave: str, agora: datetime) -> None: ...

    def encerrar_sessao(self, login: str, chave: str) -> None: ...


class RecuperacaoSenhaRepository(Protocol):
    def buscar_usuario_ativo_por_cpf(self, cpf: str) -> Linha | None: ...

    def salvar_token(self, id_usuario: int, hash_token: str, expira_em: datetime) -> None: ...

    def consumir_tentativa(self, id_usuario: int, maximo: int) -> Linha | None:
        """Conta a tentativa antes de conferir o token; None se não há token ou se o limite acabou."""

    def remover_token(self, id_usuario: int) -> None: ...

    def redefinir_senha(self, id_usuario: int, senha_hash: str, agora: datetime) -> None:
        """Troca a senha, apaga o token e derruba as sessões abertas, tudo na mesma transação."""


class GestaoUsuarioRepository(Protocol):
    def buscar_por_login(self, login: str) -> Linha | None: ...

    def buscar_por_id(self, id_usuario: int) -> Linha | None: ...

    def buscar_por_email(self, email: str) -> list[Linha]: ...

    def atualizar_email(
        self, id_usuario: int, email: str, descricao_log: str, login_autor: str, agora: datetime
    ) -> None: ...

    def atualizar_senha(self, id_usuario: int, senha_hash: str, agora: datetime) -> None: ...

    def listar_grupos(self) -> list[Linha]: ...

    def listar_usuarios_com_grupos(self) -> list[Linha]: ...

    def listar_grupos_usuario(self, id_usuario: int) -> list[str]: ...

    def substituir_grupos(
        self, id_usuario: int, grupos: list[str], descricao_log: str, login_autor: str, agora: datetime
    ) -> None: ...


class SincronizacaoRepository(Protocol):
    def trava_sincronizacao(self) -> AbstractContextManager[bool]: ...

    def listar_usuarios_base(self) -> list[Linha]: ...

    def listar_grupos(self) -> list[Linha]: ...

    def listar_grupos_usuario(self, id_usuario: int) -> list[str]: ...

    def inserir_usuario(self, colaborador: ColaboradorAtivo, senha_hash: str, status: int, agora: datetime) -> int | None: ...

    def atualizar_cadastro(
        self, id_usuario: int, colaborador: ColaboradorAtivo, email: str, status: int | None, agora: datetime
    ) -> None:
        """`status=None` preserva o status e a data da alteração manual de grupos."""

    def adicionar_grupos(self, id_usuario: int, grupos: list[str]) -> None: ...

    def excluir_usuario(self, id_usuario: int, login: str) -> None: ...


class DiretorioUsuarios(Protocol):
    """Diretório corporativo (AD). É só leitura: o portal nunca escreve nele."""

    def listar_colaboradores_ativos(self) -> list[ColaboradorAtivo]: ...


class ProtetorSenha(Protocol):
    def gerar_hash(self, senha: str) -> str: ...

    def conferir(self, senha: str, senha_hash: str) -> bool: ...


class EmissorToken(Protocol):
    def criar(self, dados: dict[str, str]) -> str: ...

    def ler(self, token: str) -> dict[str, Any]: ...

    def assinar(self, texto: str) -> str: ...


class LimitadorTentativas(Protocol):
    def verificar(self, chave: str) -> None:
        """Lança MuitasTentativasException se a chave estiver bloqueada."""

    def registrar(self, chave: str) -> None: ...

    def limpar(self, chave: str) -> None: ...
