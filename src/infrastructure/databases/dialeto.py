"""O que muda de um banco para o outro.

Os repositórios escrevem uma query só. As poucas diferenças entre SQL Server (produção)
e SQLite (demo e testes) ficam aqui, então os testes passam pelas mesmas queries da produção.
"""

from collections.abc import Sequence
from typing import Protocol


class Dialeto(Protocol):
    leitura_suja: str  # hint para relatórios sobre tabelas quentes
    trava_faixa: str  # hint para "insere se não existir" sem corrida

    def tabela(self, schema: str, nome: str) -> str: ...

    def inserir(self, tabela: str, colunas: Sequence[str], coluna_id: str) -> str: ...

    def limitar(self, select: str, quantidade: int) -> str: ...

    def dia(self, coluna: str) -> str: ...

    def segundos_entre(self, inicio: str, fim: str) -> str: ...


class DialetoSqlServer:
    leitura_suja = "WITH (NOLOCK)"
    trava_faixa = "WITH (UPDLOCK, HOLDLOCK)"

    def tabela(self, schema: str, nome: str) -> str:
        return f"{schema}.{nome}"

    def inserir(self, tabela: str, colunas: Sequence[str], coluna_id: str) -> str:
        marcadores = ", ".join("?" for _ in colunas)
        return f"INSERT INTO {tabela} ({', '.join(colunas)}) OUTPUT INSERTED.{coluna_id} VALUES ({marcadores})"

    def limitar(self, select: str, quantidade: int) -> str:
        return select.replace("SELECT", f"SELECT TOP ({int(quantidade)})", 1)

    def dia(self, coluna: str) -> str:
        return f"CAST({coluna} AS DATE)"

    def segundos_entre(self, inicio: str, fim: str) -> str:
        return f"CAST(DATEDIFF(SECOND, {inicio}, {fim}) AS DECIMAL(18, 2))"


class DialetoSqlite:
    leitura_suja = ""
    trava_faixa = ""

    def tabela(self, schema: str, nome: str) -> str:
        return f"{schema}_{nome}"

    def inserir(self, tabela: str, colunas: Sequence[str], coluna_id: str) -> str:
        marcadores = ", ".join("?" for _ in colunas)
        return f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({marcadores}) RETURNING {coluna_id}"

    def limitar(self, select: str, quantidade: int) -> str:
        return f"{select} LIMIT {int(quantidade)}"

    def dia(self, coluna: str) -> str:
        return f"DATE({coluna})"

    def segundos_entre(self, inicio: str, fim: str) -> str:
        return f"ROUND((JULIANDAY({fim}) - JULIANDAY({inicio})) * 86400)"
