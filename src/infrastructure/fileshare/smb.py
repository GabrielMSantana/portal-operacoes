from datetime import datetime
from typing import Any

from src.config.settings import ConfigArquivos
from src.infrastructure.fileshare.caminhos import Destino
from src.infrastructure.fileshare.cliente import Entrada
from src.shared.exception import IntegracaoException

ATRIBUTOS_OCULTOS = 0x2 | 0x4  # oculto e sistema


class SistemaArquivosSmb:
    """Acesso ao servidor de arquivos por SMB, sem depender de unidade mapeada no Windows."""

    def __init__(self, config: ConfigArquivos) -> None:
        import smbclient  # carregado só na produção

        self._smb = smbclient
        self._usuario = config.usuario or None
        self._senha = config.senha or None

    def listar(self, destino: Destino) -> list[Entrada]:
        caminho = self._localizar(destino)
        return [
            _montar_entrada(item.name, item.stat(), item.is_dir())
            for item in self._smb.scandir(caminho)
            if not item.is_symlink()
        ]

    def consultar(self, destino: Destino) -> Entrada:
        caminho = self._localizar(destino)
        return _montar_entrada(destino.nome, self._smb.stat(caminho), self._smb.path.isdir(caminho))

    def gravar(self, destino: Destino, conteudo: bytes) -> None:
        caminho = self._localizar(destino)
        self._smb.makedirs(caminho.rpartition("\\")[0], exist_ok=True)
        with self._smb.open_file(caminho, mode="wb") as arquivo:
            arquivo.write(conteudo)

    def ler(self, destino: Destino) -> bytes:
        with self._smb.open_file(self._localizar(destino), mode="rb") as arquivo:
            return arquivo.read()

    def _localizar(self, destino: Destino) -> str:
        self._conectar(destino.raiz.servidor)
        caminho = "\\\\" + "\\".join(destino.raiz.partes)
        for parte in destino.relativo:
            caminho = f"{caminho}\\{parte}"
            if self._smb.path.islink(caminho):
                raise FileNotFoundError(destino.caminho)
        return caminho

    def _conectar(self, servidor: str) -> None:
        """A biblioteca reaproveita a sessão aberta. Encerrá-la a cada uso derrubaria as requisições simultâneas."""
        try:
            self._smb.register_session(servidor, username=self._usuario, password=self._senha)
        except Exception as exc:
            raise IntegracaoException("Não foi possível conectar ao servidor de arquivos.") from exc


def _montar_entrada(nome: str, dados: Any, pasta: bool) -> Entrada:
    oculto = bool(int(getattr(dados, "st_file_attributes", 0) or 0) & ATRIBUTOS_OCULTOS)
    return Entrada(nome, pasta, datetime.fromtimestamp(dados.st_mtime), int(dados.st_size or 0), oculto)
