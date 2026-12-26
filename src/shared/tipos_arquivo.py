"""Nome, tipo e assinatura de arquivos enviados.

O tipo declarado pelo navegador nunca é usado: um HTML enviado como `image/png`
seria aberto como página dentro do portal.
"""

import re
import unicodedata
from pathlib import PurePosixPath
from urllib.parse import quote

TIPOS_POR_EXTENSAO = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".log": "text/plain",
    ".csv": "text/csv",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".msg": "application/vnd.ms-outlook",
    ".eml": "message/rfc822",
    ".zip": "application/zip",
    ".json": "application/json",
    ".xml": "application/xml",
}
EXTENSOES_BLOQUEADAS = {
    ".app", ".bat", ".chm", ".cmd", ".com", ".cpl", ".dll", ".exe", ".gadget", ".hta", ".htm", ".html", ".jar",
    ".js", ".jse", ".lnk", ".mht", ".mhtml", ".msc", ".msi", ".msp", ".pif", ".ps1", ".psm1", ".reg", ".scf",
    ".scr", ".sh", ".svg", ".sys", ".url", ".vb", ".vbe", ".vbs", ".wsf", ".wsh", ".xhtml",
}  # fmt: skip
ASSINATURAS = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/gif": (b"GIF87a", b"GIF89a"),
    "image/webp": (b"RIFF",),
    "application/pdf": (b"%PDF-",),
}


def extensao(nome: str) -> str:
    return PurePosixPath(nome.strip().rstrip(". ").lower()).suffix


def nome_seguro(nome: str, padrao: str) -> str:
    """Só o nome do arquivo, sem pasta, caracteres de controle nem reservados do Windows."""
    base = unicodedata.normalize("NFC", nome or "").replace("\\", "/").rsplit("/", 1)[-1]
    limpo = re.sub(r'[\x00-\x1f\x7f<>:"|?*]', "", base).strip(" .")
    if len(limpo) > 150:
        limpo = limpo[: 150 - len(extensao(limpo))] + extensao(limpo)
    return limpo or padrao


def tipo_conteudo(nome: str) -> str:
    return TIPOS_POR_EXTENSAO.get(extensao(nome), "application/octet-stream")


def pode_abrir_no_navegador(nome: str, conteudo: bytes) -> bool:
    """Imagem ou PDF de verdade: a extensão e a assinatura do conteúdo precisam concordar."""
    tipo = tipo_conteudo(nome)
    if tipo == "image/webp" and conteudo[8:12] != b"WEBP":
        return False
    return conteudo.startswith(ASSINATURAS.get(tipo, ())) if tipo in ASSINATURAS else False


def cabecalho_download(nome: str, embutido: bool = False) -> str:
    """Content-Disposition no formato da RFC 5987: aspas e quebras de linha no nome não viram cabeçalho."""
    return f"{'inline' if embutido else 'attachment'}; filename*=UTF-8''{quote(nome, safe='')}"
