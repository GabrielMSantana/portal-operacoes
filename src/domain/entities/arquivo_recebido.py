from dataclasses import dataclass


@dataclass(frozen=True)
class ArquivoRecebido:
    """Arquivo enviado pelo usuário, já lido e dentro do limite de tamanho."""

    nome: str
    conteudo: bytes


@dataclass(frozen=True)
class AnexoEmail:
    nome: str
    conteudo: bytes
    tipo: str = "application/octet-stream"
