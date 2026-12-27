import smtplib
import ssl
from collections.abc import Sequence

from src.config.settings import ConfigSmtp
from src.domain.entities.arquivo_recebido import AnexoEmail
from src.infrastructure.mail.mensagem import montar_mensagem
from src.shared.exception import IntegracaoException


class EnviadorSmtp:
    TIMEOUT_SEGUNDOS = 30

    def __init__(self, config: ConfigSmtp) -> None:
        self.config = config

    def enviar_html(
        self, destinatarios: Sequence[str], assunto: str, html: str, anexos: Sequence[AnexoEmail] = ()
    ) -> None:
        mensagem = montar_mensagem(self.config.usuario, destinatarios, assunto, html, anexos)
        try:
            with smtplib.SMTP_SSL(
                self.config.host,
                self.config.porta,
                timeout=self.TIMEOUT_SEGUNDOS,
                context=ssl.create_default_context(),
            ) as smtp:
                smtp.login(self.config.usuario, self.config.senha)
                smtp.send_message(mensagem)
        except (OSError, smtplib.SMTPException) as exc:
            raise IntegracaoException("Falha ao enviar o e-mail.") from exc
