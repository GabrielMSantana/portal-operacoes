"""Relógio injetável e formatação de datas.

O SQL Server devolve date/time/datetime e o SQLite devolve texto ISO; as funções
aceitam os dois, para que a resposta da API seja a mesma com qualquer banco.
"""

from collections.abc import Callable
from datetime import date, datetime, time

Relogio = Callable[[], datetime]


def para_datetime(valor: object) -> datetime | None:
    if isinstance(valor, datetime):
        return valor
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor))
    except ValueError:
        return None


def texto_data(valor: object) -> str:
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%Y-%m-%d")
    return str(valor or "")[:10]


def texto_hora(valor: object) -> str:
    if isinstance(valor, (time, datetime)):
        return valor.strftime("%H:%M:%S")
    return str(valor or "")[:8]


def texto_data_hora(valor: object) -> str:
    momento = para_datetime(valor)
    return momento.strftime("%Y-%m-%d %H:%M:%S") if momento else ""
