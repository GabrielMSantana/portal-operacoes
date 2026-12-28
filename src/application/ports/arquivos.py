from datetime import datetime
from typing import Protocol

from src.domain.entities.arquivo import ArquivoCompartilhado, EventoAuditoriaArquivo, ItemCompartilhado


class CompartilhamentoArquivos(Protocol):
    """Caminhos entram e saem no formato //servidor/compartilhamento/pasta/arquivo."""

    def listar(self, caminho: str) -> list[ArquivoCompartilhado]:
        """Arquivos da pasta e das subpastas."""

    def navegar(self, caminho: str) -> tuple[str, list[ItemCompartilhado]]:
        """Caminho atual e itens diretos da pasta."""

    def resolver_destinos(self, nomes: list[str], destino: str) -> list[str]:
        """Caminho completo em que cada arquivo será gravado. `destino` pode ser uma pasta ou, com um arquivo só, o nome final."""

    def salvar(self, caminho_arquivo: str, conteudo: bytes) -> ArquivoCompartilhado: ...

    def ler(self, caminho_arquivo: str) -> tuple[str, bytes]:
        """Caminho completo resolvido e conteúdo."""


class AuditoriaArquivosRepository(Protocol):
    def registrar(self, eventos: list[EventoAuditoriaArquivo], agora: datetime) -> None: ...
