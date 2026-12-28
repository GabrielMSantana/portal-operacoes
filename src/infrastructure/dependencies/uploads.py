from fastapi import UploadFile

from src.domain.entities.arquivo_recebido import ArquivoRecebido
from src.shared.exception import PortalException


def ler_upload(arquivo: UploadFile, limite_mb: int) -> ArquivoRecebido:
    """Lê no máximo o limite mais um byte: um arquivo maior nunca vai inteiro para a memória."""
    limite = limite_mb * 1024 * 1024
    conteudo = arquivo.file.read(limite + 1)
    if len(conteudo) > limite:
        raise PortalException(f"Cada arquivo deve ter no máximo {limite_mb} MB.", status_code=413)
    return ArquivoRecebido(arquivo.filename or "", conteudo)


def ler_uploads(arquivos: list[UploadFile] | None, limite_mb: int, maximo: int) -> list[ArquivoRecebido]:
    enviados = [arquivo for arquivo in arquivos or [] if arquivo.filename]
    if len(enviados) > maximo:
        raise PortalException(f"Envie no máximo {maximo} arquivos por vez.")
    return [ler_upload(arquivo, limite_mb) for arquivo in enviados]
