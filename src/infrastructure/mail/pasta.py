from collections.abc import Sequence
from pathlib import Path
from threading import Lock

from src.domain.entities.arquivo_recebido import AnexoEmail
from src.infrastructure.mail.mensagem import montar_mensagem
from src.shared.exception import IntegracaoException


class EnviadorPasta:
    """Demo e testes: grava cada mensagem como .eml em vez de enviar. O arquivo abre em qualquer leitor de e-mail."""

    def __init__(self, pasta: Path) -> None:
        self.pasta = pasta
        self._trava = Lock()

    def enviar_html(
        self, destinatarios: Sequence[str], assunto: str, html: str, anexos: Sequence[AnexoEmail] = ()
    ) -> None:
        mensagem = montar_mensagem("portal@example.com", destinatarios, assunto, html, anexos)
        try:
            with self._trava:
                self.pasta.mkdir(parents=True, exist_ok=True)
                numero = len(list(self.pasta.glob("*.eml"))) + 1
                (self.pasta / f"{numero:04d}.eml").write_bytes(mensagem.as_bytes())
        except OSError as exc:
            raise IntegracaoException("Falha ao gravar o e-mail.") from exc
