from collections.abc import Sequence
from typing import Any, Protocol

from src.domain.entities.arquivo_recebido import AnexoEmail


class EnviadorEmail(Protocol):
    def enviar_html(
        self, destinatarios: Sequence[str], assunto: str, html: str, anexos: Sequence[AnexoEmail] = ()
    ) -> None: ...


class GeradorPdf(Protocol):
    """Recebe HTML já sanitizado."""

    def gerar_ata(self, html: str, visita: dict[str, Any]) -> bytes: ...

    def gerar_relatorio(self, html: str) -> bytes: ...
