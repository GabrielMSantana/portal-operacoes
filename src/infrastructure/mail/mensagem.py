from collections.abc import Sequence
from email.message import EmailMessage

from src.domain.entities.arquivo_recebido import AnexoEmail


def montar_mensagem(
    remetente: str, destinatarios: Sequence[str], assunto: str, html: str, anexos: Sequence[AnexoEmail]
) -> EmailMessage:
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = ", ".join(destinatarios)
    mensagem.set_content("Seu cliente de e-mail não suporta HTML.")
    mensagem.add_alternative(html, subtype="html")
    for anexo in anexos:
        principal, _, subtipo = anexo.tipo.partition("/")
        if principal == "message":  # um .eml anexado precisa ir como arquivo, não como mensagem encaminhada
            principal, subtipo = "application", "octet-stream"
        mensagem.add_attachment(anexo.conteudo, maintype=principal, subtype=subtipo, filename=anexo.nome)
    return mensagem
