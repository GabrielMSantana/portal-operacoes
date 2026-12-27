from datetime import datetime

from src.domain.status_usuario import (
    STATUS_USUARIO_ATIVO,
    STATUS_USUARIO_DESATIVADO,
    STATUS_USUARIO_PRIMEIRO_ACESSO,
)
from src.infrastructure.databases.banco import Banco, Linha


class SqlRecuperacaoSenhaRepository:
    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.usuarios = banco.dialeto.tabela("portal", "TB_USUARIO")
        self.sessoes = banco.dialeto.tabela("portal", "TB_SESSAO")
        self.tokens = banco.dialeto.tabela("portal", "TB_RECUPERACAO_SENHA")

    def buscar_usuario_ativo_por_cpf(self, cpf: str) -> Linha | None:
        return self.banco.buscar_um(
            f"""
            SELECT ID AS id, NM_LOGIN AS nm_login, NM_COLABORADOR AS nm_colaborador, EMAIL AS email
            FROM {self.usuarios}
            WHERE NU_CPF_COLABORADOR = ? AND TP_STATUS <> ?
            """,
            [cpf, STATUS_USUARIO_DESATIVADO],
        )

    def salvar_token(self, id_usuario: int, hash_token: str, expira_em: datetime) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(f"DELETE FROM {self.tokens} WHERE ID_USUARIO = ?", [id_usuario])
            transacao.executar(
                f"INSERT INTO {self.tokens} (ID_USUARIO, HASH_TOKEN, DT_EXPIRACAO, QT_TENTATIVAS) VALUES (?, ?, ?, 0)",
                [id_usuario, hash_token, expira_em],
            )

    def consumir_tentativa(self, id_usuario: int, maximo: int) -> Linha | None:
        with self.banco.transacao() as transacao:
            contadas = transacao.executar(
                f"UPDATE {self.tokens} SET QT_TENTATIVAS = QT_TENTATIVAS + 1 WHERE ID_USUARIO = ? AND QT_TENTATIVAS < ?",
                [id_usuario, maximo],
            )
            if not contadas:
                return None
            return transacao.buscar_um(
                f"SELECT HASH_TOKEN AS hash_token, DT_EXPIRACAO AS expira_em FROM {self.tokens} WHERE ID_USUARIO = ?",
                [id_usuario],
            )

    def remover_token(self, id_usuario: int) -> None:
        self.banco.executar(f"DELETE FROM {self.tokens} WHERE ID_USUARIO = ?", [id_usuario])

    def redefinir_senha(self, id_usuario: int, senha_hash: str, agora: datetime) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(
                f"""
                UPDATE {self.usuarios}
                SET SENHA_HASH = ?,
                    TP_STATUS = CASE WHEN TP_STATUS = ? THEN ? ELSE TP_STATUS END,
                    DT_ATUALIZACAO = ?
                WHERE ID = ?
                """,
                [senha_hash, STATUS_USUARIO_PRIMEIRO_ACESSO, STATUS_USUARIO_ATIVO, agora, id_usuario],
            )
            transacao.executar(f"DELETE FROM {self.tokens} WHERE ID_USUARIO = ?", [id_usuario])
            transacao.executar(
                f"DELETE FROM {self.sessoes} WHERE NM_LOGIN = (SELECT NM_LOGIN FROM {self.usuarios} WHERE ID = ?)",
                [id_usuario],
            )
