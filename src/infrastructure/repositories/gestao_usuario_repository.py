from contextlib import AbstractContextManager
from datetime import datetime

from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.domain.status_usuario import (
    STATUS_USUARIO_ATIVO,
    STATUS_USUARIO_OVERRIDE_GRUPO,
    STATUS_USUARIO_PRIMEIRO_ACESSO,
)
from src.infrastructure.databases.banco import Banco, Linha, Transacao

COLUNAS_USUARIO = """
    ID AS id,
    NM_LOGIN AS nm_login,
    NU_CPF_COLABORADOR AS nu_cpf_colaborador,
    NM_COLABORADOR AS nm_colaborador,
    EMAIL AS email,
    TP_STATUS AS status,
    DT_ATUALIZACAO AS dt_atualizacao
"""


class SqlGestaoUsuarioRepository:
    """Atende a gestão de permissões e a sincronização com o diretório (dois contratos)."""

    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.usuarios = banco.dialeto.tabela("portal", "TB_USUARIO")
        self.grupos = banco.dialeto.tabela("portal", "TB_GRUPO")
        self.usuarios_grupos = banco.dialeto.tabela("portal", "TB_USUARIO_GRUPO")
        self.sessoes = banco.dialeto.tabela("portal", "TB_SESSAO")
        self.tokens = banco.dialeto.tabela("portal", "TB_RECUPERACAO_SENHA")
        self.log = banco.dialeto.tabela("portal", "TB_LOG_ALTERACAO_USUARIO")

    def buscar_por_login(self, login: str) -> Linha | None:
        return self.banco.buscar_um(f"SELECT {COLUNAS_USUARIO} FROM {self.usuarios} WHERE NM_LOGIN = ?", [login.upper()])

    def buscar_por_id(self, id_usuario: int) -> Linha | None:
        return self.banco.buscar_um(f"SELECT {COLUNAS_USUARIO} FROM {self.usuarios} WHERE ID = ?", [id_usuario])

    def buscar_por_email(self, email: str) -> list[Linha]:
        return self.banco.buscar_todos(
            f"SELECT {COLUNAS_USUARIO} FROM {self.usuarios} WHERE LOWER(LTRIM(RTRIM(COALESCE(EMAIL, '')))) = ?",
            [email.strip().lower()],
        )

    def atualizar_email(self, id_usuario: int, email: str, descricao_log: str, login_autor: str, agora: datetime) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(f"UPDATE {self.usuarios} SET EMAIL = ? WHERE ID = ?", [email, id_usuario])
            self._registrar_log(transacao, id_usuario, descricao_log, login_autor, agora)

    def atualizar_senha(self, id_usuario: int, senha_hash: str, agora: datetime) -> None:
        self.banco.executar(
            f"""
            UPDATE {self.usuarios}
            SET SENHA_HASH = ?,
                TP_STATUS = CASE WHEN TP_STATUS = ? THEN ? ELSE TP_STATUS END,
                DT_ATUALIZACAO = ?
            WHERE ID = ?
            """,
            [senha_hash, STATUS_USUARIO_PRIMEIRO_ACESSO, STATUS_USUARIO_ATIVO, agora, id_usuario],
        )

    def listar_grupos(self) -> list[Linha]:
        return self.banco.buscar_todos(f"SELECT ID AS id_grupo, NM_GRUPO AS nm_grupo FROM {self.grupos} ORDER BY NM_GRUPO")

    def listar_usuarios_com_grupos(self) -> list[Linha]:
        return self.banco.buscar_todos(
            f"""
            SELECT
                U.ID AS id_usuario,
                U.NM_LOGIN AS nm_login,
                U.NM_COLABORADOR AS nm_colaborador,
                U.NU_CPF_COLABORADOR AS nu_cpf_colaborador,
                U.NM_FUNCAO AS nm_funcao,
                U.CENTRO_CUSTO AS centro_custo,
                U.EMAIL AS email,
                U.TP_STATUS AS status,
                G.NM_GRUPO AS nm_grupo
            FROM {self.usuarios} AS U
            LEFT JOIN {self.usuarios_grupos} AS UG ON UG.ID_USUARIO = U.ID
            LEFT JOIN {self.grupos} AS G ON G.ID = UG.ID_GRUPO
            ORDER BY U.NM_LOGIN, G.NM_GRUPO
            """
        )

    def listar_grupos_usuario(self, id_usuario: int) -> list[str]:
        linhas = self.banco.buscar_todos(
            f"""
            SELECT G.NM_GRUPO AS nm_grupo
            FROM {self.usuarios_grupos} AS UG
            INNER JOIN {self.grupos} AS G ON G.ID = UG.ID_GRUPO
            WHERE UG.ID_USUARIO = ?
            ORDER BY G.NM_GRUPO
            """,
            [id_usuario],
        )
        return [linha["nm_grupo"] for linha in linhas]

    def substituir_grupos(
        self, id_usuario: int, grupos: list[str], descricao_log: str, login_autor: str, agora: datetime
    ) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(f"DELETE FROM {self.usuarios_grupos} WHERE ID_USUARIO = ?", [id_usuario])
            self._inserir_grupos(transacao, id_usuario, grupos)
            transacao.executar(
                f"UPDATE {self.usuarios} SET TP_STATUS = ?, DT_ATUALIZACAO = ? WHERE ID = ?",
                [STATUS_USUARIO_OVERRIDE_GRUPO, agora, id_usuario],
            )
            self._registrar_log(transacao, id_usuario, descricao_log, login_autor, agora)

    # Sincronização com o diretório

    def trava_sincronizacao(self) -> AbstractContextManager[bool]:
        return self.banco.trava_exclusiva("PORTAL_SINCRONIZACAO_USUARIOS")

    def listar_usuarios_base(self) -> list[Linha]:
        return self.banco.buscar_todos(f"SELECT {COLUNAS_USUARIO} FROM {self.usuarios}")

    def inserir_usuario(self, colaborador: ColaboradorAtivo, senha_hash: str, status: int, agora: datetime) -> int | None:
        with self.banco.transacao() as transacao:
            inseridos = transacao.executar(
                f"""
                INSERT INTO {self.usuarios} (
                    NM_LOGIN, SENHA_HASH, NM_COLABORADOR, NU_CPF_COLABORADOR, NM_FUNCAO, DESC_FUNCAO,
                    CENTRO_CUSTO, EMAIL, TP_STATUS, DT_CRIACAO, DT_ATUALIZACAO
                )
                SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                WHERE NOT EXISTS (
                    SELECT 1 FROM {self.usuarios} {self.banco.dialeto.trava_faixa}
                    WHERE NM_LOGIN = ? OR NU_CPF_COLABORADOR = ?
                )
                """,
                [
                    colaborador.login,
                    senha_hash,
                    colaborador.nome,
                    colaborador.cpf,
                    colaborador.nm_funcao,
                    colaborador.desc_funcao,
                    colaborador.centro_custo,
                    colaborador.email,
                    status,
                    agora,
                    agora,
                    colaborador.login,
                    colaborador.cpf,
                ],
            )
            if inseridos < 1:
                return None
            linha = transacao.buscar_um(f"SELECT ID AS id FROM {self.usuarios} WHERE NM_LOGIN = ?", [colaborador.login])
            return int(linha["id"]) if linha else None

    def atualizar_cadastro(
        self, id_usuario: int, colaborador: ColaboradorAtivo, email: str, status: int | None, agora: datetime
    ) -> None:
        campos = [
            "NM_LOGIN = ?",
            "NM_COLABORADOR = ?",
            "NU_CPF_COLABORADOR = ?",
            "NM_FUNCAO = ?",
            "DESC_FUNCAO = ?",
            "CENTRO_CUSTO = ?",
            "EMAIL = ?",
        ]
        parametros: list[object] = [
            colaborador.login,
            colaborador.nome,
            colaborador.cpf,
            colaborador.nm_funcao,
            colaborador.desc_funcao,
            colaborador.centro_custo,
            email,
        ]
        if status is not None:
            campos += ["TP_STATUS = ?", "DT_ATUALIZACAO = ?"]
            parametros += [status, agora]
        self.banco.executar(f"UPDATE {self.usuarios} SET {', '.join(campos)} WHERE ID = ?", [*parametros, id_usuario])

    def adicionar_grupos(self, id_usuario: int, grupos: list[str]) -> None:
        with self.banco.transacao() as transacao:
            self._inserir_grupos(transacao, id_usuario, grupos)

    def excluir_usuario(self, id_usuario: int, login: str) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(f"DELETE FROM {self.usuarios_grupos} WHERE ID_USUARIO = ?", [id_usuario])
            transacao.executar(f"DELETE FROM {self.tokens} WHERE ID_USUARIO = ?", [id_usuario])
            transacao.executar(f"DELETE FROM {self.sessoes} WHERE NM_LOGIN = ?", [login])
            transacao.executar(f"DELETE FROM {self.usuarios} WHERE ID = ?", [id_usuario])

    def _inserir_grupos(self, transacao: Transacao, id_usuario: int, grupos: list[str]) -> None:
        if not grupos:
            return
        marcadores = ", ".join("?" for _ in grupos)
        transacao.executar(
            f"""
            INSERT INTO {self.usuarios_grupos} (ID_USUARIO, ID_GRUPO)
            SELECT ?, ID FROM {self.grupos} WHERE NM_GRUPO IN ({marcadores})
            """,
            [id_usuario, *grupos],
        )

    def _registrar_log(
        self, transacao: Transacao, id_usuario: int, descricao: str, login_autor: str, agora: datetime
    ) -> None:
        transacao.executar(
            f"""
            INSERT INTO {self.log} (NM_LOGIN_ALTERADO, DESC_ALTERACAO, NM_LOGIN_ALTERACAO, DT_ALTERACAO)
            SELECT NM_LOGIN, ?, ?, ? FROM {self.usuarios} WHERE ID = ?
            """,
            [descricao, login_autor, agora, id_usuario],
        )
