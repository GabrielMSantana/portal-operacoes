from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from src.config.settings import ConfigSqlServer
from src.infrastructure.databases.banco import Banco
from src.infrastructure.databases.dialeto import DialetoSqlServer


def montar_string_conexao(config: ConfigSqlServer) -> str:
    def valor(texto: str) -> str:
        # Entre chaves, `;` e `=` na senha não quebram a string de conexão.
        return "{" + texto.replace("}", "}}") + "}"

    return ";".join(
        [
            f"DRIVER={valor(config.driver)}",
            f"SERVER={config.host}",
            f"DATABASE={config.banco}",
            f"UID={valor(config.usuario)}",
            f"PWD={valor(config.senha)}",
            "Encrypt=yes",
            f"TrustServerCertificate={'yes' if config.confiar_certificado else 'no'}",
        ]
    )


class BancoSqlServer(Banco):
    dialeto = DialetoSqlServer()

    def __init__(self, config: ConfigSqlServer) -> None:
        import pyodbc  # só a produção precisa do driver ODBC instalado

        self._pyodbc = pyodbc
        self._string_conexao = montar_string_conexao(config)

    def _conectar(self) -> Any:
        return self._pyodbc.connect(self._string_conexao)

    @contextmanager
    def trava_exclusiva(self, nome: str) -> Iterator[bool]:
        """`sp_getapplock` por sessão: duas instâncias da API não sincronizam usuários ao mesmo tempo."""
        conexao = self._conectar()
        try:
            cursor = conexao.cursor()
            cursor.execute(
                """
                SET NOCOUNT ON;
                DECLARE @resultado INT;
                EXEC @resultado = sp_getapplock
                    @Resource = ?, @LockMode = 'Exclusive', @LockOwner = 'Session', @LockTimeout = 0;
                SELECT @resultado;
                """,
                (nome,),
            )
            linha = cursor.fetchone()
            obtida = bool(linha) and linha[0] is not None and int(linha[0]) >= 0
            try:
                yield obtida
            finally:
                if obtida:
                    cursor.execute("EXEC sp_releaseapplock @Resource = ?, @LockOwner = 'Session';", (nome,))
        finally:
            conexao.close()
