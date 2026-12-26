from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from typing import Any

from src.infrastructure.databases.dialeto import Dialeto

Linha = dict[str, Any]


class Transacao:
    """Comandos que valem juntos: confirma tudo no fim ou desfaz tudo se algo falhar."""

    def __init__(self, cursor: Any, adaptar) -> None:
        self._cursor = cursor
        self._adaptar = adaptar

    def executar(self, sql: str, parametros: Sequence[object] = ()) -> int:
        self._cursor.execute(sql, self._adaptar(parametros))
        return int(self._cursor.rowcount)

    def executar_varios(self, sql: str, lista: Sequence[Sequence[object]]) -> None:
        self._cursor.executemany(sql, [self._adaptar(parametros) for parametros in lista])

    def buscar_todos(self, sql: str, parametros: Sequence[object] = ()) -> list[Linha]:
        self._cursor.execute(sql, self._adaptar(parametros))
        colunas = [coluna[0] for coluna in self._cursor.description]
        return [dict(zip(colunas, linha, strict=True)) for linha in self._cursor.fetchall()]

    def buscar_um(self, sql: str, parametros: Sequence[object] = ()) -> Linha | None:
        linhas = self.buscar_todos(sql, parametros)
        return linhas[0] if linhas else None

    def inserir(self, sql: str, parametros: Sequence[object]) -> int:
        """Executa um INSERT montado por `Dialeto.inserir` e devolve o ID gerado."""
        self._cursor.execute(sql, self._adaptar(parametros))
        return int(self._cursor.fetchall()[0][0])


class Banco(ABC):
    dialeto: Dialeto

    @abstractmethod
    def _conectar(self) -> Any: ...

    @abstractmethod
    def trava_exclusiva(self, nome: str) -> AbstractContextManager[bool]:
        """Trava entre processos. Entrega False, sem esperar, se outra instância já a tem."""

    def _adaptar(self, parametros: Sequence[object]) -> tuple[object, ...]:
        return tuple(parametros)

    @contextmanager
    def transacao(self) -> Iterator[Transacao]:
        conexao = self._conectar()
        try:
            yield Transacao(conexao.cursor(), self._adaptar)
            conexao.commit()
        except BaseException:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def buscar_todos(self, sql: str, parametros: Sequence[object] = ()) -> list[Linha]:
        with self.transacao() as transacao:
            return transacao.buscar_todos(sql, parametros)

    def buscar_um(self, sql: str, parametros: Sequence[object] = ()) -> Linha | None:
        with self.transacao() as transacao:
            return transacao.buscar_um(sql, parametros)

    def executar(self, sql: str, parametros: Sequence[object] = ()) -> int:
        with self.transacao() as transacao:
            return transacao.executar(sql, parametros)

    def inserir(self, sql: str, parametros: Sequence[object]) -> int:
        with self.transacao() as transacao:
            return transacao.inserir(sql, parametros)
