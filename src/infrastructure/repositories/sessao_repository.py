from datetime import datetime

from src.domain.status_usuario import STATUS_USUARIO_DESATIVADO
from src.infrastructure.databases.banco import Banco, Linha
from src.shared.tempo import para_datetime


class SqlSessaoRepository:
    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.usuarios = banco.dialeto.tabela("portal", "TB_USUARIO")
        self.grupos = banco.dialeto.tabela("portal", "TB_GRUPO")
        self.usuarios_grupos = banco.dialeto.tabela("portal", "TB_USUARIO_GRUPO")
        self.sessoes = banco.dialeto.tabela("portal", "TB_SESSAO")

    def buscar_usuario_ativo(self, login: str) -> Linha | None:
        return self.banco.buscar_um(
            f"""
            SELECT
                NM_LOGIN AS nm_login,
                SENHA_HASH AS senha_hash,
                NM_COLABORADOR AS nm_colaborador,
                NU_CPF_COLABORADOR AS nu_cpf_colaborador,
                NM_FUNCAO AS nm_funcao,
                DESC_FUNCAO AS desc_funcao,
                CENTRO_CUSTO AS centro_custo,
                EMAIL AS email,
                TP_STATUS AS status
            FROM {self.usuarios}
            WHERE NM_LOGIN = ? AND TP_STATUS <> ?
            """,
            [login, STATUS_USUARIO_DESATIVADO],
        )

    def listar_grupos(self, login: str) -> list[str]:
        linhas = self.banco.buscar_todos(
            f"""
            SELECT G.NM_GRUPO AS nm_grupo
            FROM {self.usuarios} AS U
            INNER JOIN {self.usuarios_grupos} AS UG ON UG.ID_USUARIO = U.ID
            INNER JOIN {self.grupos} AS G ON G.ID = UG.ID_GRUPO
            WHERE U.NM_LOGIN = ?
            ORDER BY G.NM_GRUPO
            """,
            [login],
        )
        return [linha["nm_grupo"] for linha in linhas]

    def abrir_sessao(self, login: str, chave: str, agora: datetime) -> None:
        with self.banco.transacao() as transacao:
            transacao.executar(f"DELETE FROM {self.sessoes} WHERE NM_LOGIN = ?", [login])
            transacao.executar(
                f"INSERT INTO {self.sessoes} (NM_LOGIN, CHAVE, DT_ACESSO) VALUES (?, ?, ?)", [login, chave, agora]
            )

    def buscar_ultimo_acesso(self, login: str, chave: str) -> datetime | None:
        linha = self.banco.buscar_um(
            f"SELECT DT_ACESSO AS dt_acesso FROM {self.sessoes} WHERE NM_LOGIN = ? AND CHAVE = ?", [login, chave]
        )
        return para_datetime(linha["dt_acesso"]) if linha else None

    def registrar_acesso(self, login: str, chave: str, agora: datetime) -> None:
        self.banco.executar(
            f"UPDATE {self.sessoes} SET DT_ACESSO = ? WHERE NM_LOGIN = ? AND CHAVE = ?", [agora, login, chave]
        )

    def encerrar_sessao(self, login: str, chave: str) -> None:
        self.banco.executar(f"DELETE FROM {self.sessoes} WHERE NM_LOGIN = ? AND CHAVE = ?", [login, chave])
