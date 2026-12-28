from dataclasses import astuple, fields
from datetime import datetime

from src.domain.entities.arquivo import EventoAuditoriaArquivo
from src.infrastructure.databases.banco import Banco


class SqlAuditoriaArquivosRepository:
    # As colunas têm o mesmo nome e a mesma ordem dos campos do evento.
    COLUNAS = tuple(campo.name.upper() for campo in fields(EventoAuditoriaArquivo))

    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.tabela = banco.dialeto.tabela("portal", "TB_LOG_ARQUIVO")

    def registrar(self, eventos: list[EventoAuditoriaArquivo], agora: datetime) -> None:
        if not eventos:
            return
        colunas = (*self.COLUNAS, "DT_OPERACAO")
        with self.banco.transacao() as transacao:
            transacao.executar_varios(
                f"INSERT INTO {self.tabela} ({', '.join(colunas)}) VALUES ({', '.join('?' for _ in colunas)})",
                [(*astuple(evento), agora) for evento in eventos],
            )
