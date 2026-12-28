from dataclasses import dataclass
from datetime import date
from typing import Any, Protocol

Linha = dict[str, Any]


@dataclass(frozen=True)
class FiltroEnvios:
    inicio: date
    fim: date
    id_cedente: int | None = None
    grupo: str | None = None
    canal: str | None = None
    status: str | None = None


class PainelEmailsRepository(Protocol):
    def listar_carteiras(self) -> list[Linha]: ...

    def listar_valores(self, coluna: str) -> list[str]: ...

    def buscar_resumo(self, filtro: FiltroEnvios) -> Linha: ...

    def contar_por_dia(self, filtro: FiltroEnvios) -> list[Linha]: ...

    def contar_por(self, coluna: str, filtro: FiltroEnvios, limite: int | None = None) -> list[Linha]: ...

    def listar_detalhes(self, filtro: FiltroEnvios) -> list[Linha]: ...
