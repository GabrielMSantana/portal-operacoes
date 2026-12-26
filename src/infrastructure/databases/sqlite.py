import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from threading import Lock

from src.infrastructure.databases.banco import Banco
from src.infrastructure.databases.dialeto import DialetoSqlite

ESQUEMA = Path(__file__).with_name("esquema_sqlite.sql")


class BancoSqlite(Banco):
    """Banco da demo e dos testes. Roda as mesmas queries dos repositórios de produção."""

    dialeto = DialetoSqlite()

    def __init__(self, caminho: Path) -> None:
        self._caminho = caminho
        self._travas: dict[str, Lock] = {}

    def criar_tabelas(self) -> None:
        self._caminho.parent.mkdir(parents=True, exist_ok=True)
        conexao = self._conectar()
        try:
            conexao.execute("PRAGMA journal_mode = WAL")
            conexao.executescript(ESQUEMA.read_text(encoding="utf-8"))
        finally:
            conexao.close()

    def _conectar(self) -> sqlite3.Connection:
        conexao = sqlite3.connect(self._caminho, timeout=10)
        conexao.execute("PRAGMA synchronous = OFF")
        conexao.execute("PRAGMA foreign_keys = ON")
        return conexao

    def _adaptar(self, parametros: Sequence[object]) -> tuple[object, ...]:
        return tuple(_para_texto(valor) for valor in parametros)

    @contextmanager
    def trava_exclusiva(self, nome: str) -> Iterator[bool]:
        trava = self._travas.setdefault(nome, Lock())
        obtida = trava.acquire(blocking=False)
        try:
            yield obtida
        finally:
            if obtida:
                trava.release()


def _para_texto(valor: object) -> object:
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    return valor.isoformat() if isinstance(valor, date) else valor
