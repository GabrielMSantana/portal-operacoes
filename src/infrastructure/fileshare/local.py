import os
from datetime import datetime
from pathlib import Path

from src.infrastructure.fileshare.caminhos import Destino
from src.infrastructure.fileshare.cliente import Entrada


class SistemaArquivosLocal:
    """Pasta local no lugar da rede. Cada raiz vira <base>/<servidor>/<compartilhamento>."""

    def __init__(self, base: Path) -> None:
        self.base = base.resolve()

    def listar(self, destino: Destino) -> list[Entrada]:
        with os.scandir(self._localizar(destino)) as itens:
            return [
                _montar_entrada(item.name, item.stat(follow_symlinks=False), item.is_dir(follow_symlinks=False))
                for item in itens
                if not item.is_symlink() and not item.is_junction()
            ]

    def consultar(self, destino: Destino) -> Entrada:
        caminho = self._localizar(destino)
        return _montar_entrada(destino.nome, caminho.stat(), caminho.is_dir())

    def gravar(self, destino: Destino, conteudo: bytes) -> None:
        caminho = self._localizar(destino)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_bytes(conteudo)

    def ler(self, destino: Destino) -> bytes:
        return self._localizar(destino).read_bytes()

    def _localizar(self, destino: Destino) -> Path:
        raiz = self.base.joinpath(*destino.raiz.partes)
        caminho = raiz.joinpath(*destino.relativo)
        # resolve() segue links: um atalho dentro da raiz não pode levar para fora dela.
        if not caminho.resolve().is_relative_to(raiz.resolve()):
            raise FileNotFoundError(destino.caminho)
        return caminho


def _montar_entrada(nome: str, dados: os.stat_result, pasta: bool) -> Entrada:
    return Entrada(nome, pasta, datetime.fromtimestamp(dados.st_mtime), int(dados.st_size))
