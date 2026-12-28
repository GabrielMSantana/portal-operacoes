"""Interpretação dos caminhos //servidor/compartilhamento/pasta recebidos da tela.

Tudo o que chega do usuário passa por aqui antes de tocar no disco ou na rede:
só existem caminhos dentro das raízes configuradas em FILES_SHARE_PATHS.
"""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from src.shared.exception import ConfiguracaoException, PortalException

NOMES_RESERVADOS = re.compile(r"(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(\..*)?", re.IGNORECASE)
CARACTERES_PROIBIDOS = re.compile(r'[\x00-\x1f\x7f<>:"|?*]')


@dataclass(frozen=True)
class Raiz:
    """Pasta liberada para o portal: servidor, compartilhamento e, se houver, subpastas."""

    partes: tuple[str, ...]

    @property
    def servidor(self) -> str:
        return self.partes[0]

    @property
    def compartilhamento(self) -> str:
        return self.partes[1]

    @property
    def caminho(self) -> str:
        return "//" + "/".join(self.partes)


@dataclass(frozen=True)
class Destino:
    raiz: Raiz
    relativo: tuple[str, ...]

    @property
    def caminho(self) -> str:
        return "//" + "/".join((*self.raiz.partes, *self.relativo))

    @property
    def caminho_relativo(self) -> str:
        return "/".join(self.relativo)

    @property
    def nome(self) -> str:
        return self.relativo[-1] if self.relativo else self.raiz.partes[-1]

    def filho(self, nome: str) -> "Destino":
        return Destino(self.raiz, (*self.relativo, validar_nome(nome)))


def validar_nome(nome: str) -> str:
    """Recusa o que o Windows reinterpretaria: `..`, `arquivo.txt:oculto`, `NUL`, `arquivo.exe.`."""
    if nome in {"", ".", ".."}:
        raise PortalException("Não é permitido navegar para fora da raiz do compartilhamento.")
    if CARACTERES_PROIBIDOS.search(nome) or "/" in nome or "\\" in nome or nome != nome.strip() or nome.endswith("."):
        raise PortalException("O caminho contém caracteres não permitidos.")
    if NOMES_RESERVADOS.fullmatch(nome) or len(nome) > 255:
        raise PortalException("O caminho contém um nome não permitido.")
    return nome


def nome_enviado(nome: str) -> str:
    """O navegador pode mandar o caminho local junto; só o nome interessa."""
    return validar_nome(PurePosixPath(nome.replace("\\", "/")).name)


class ResolvedorCaminhos:
    def __init__(self, raizes: tuple[str, ...]) -> None:
        self.raizes = [self._ler_raiz(raiz) for raiz in raizes]
        if not self.raizes:
            raise ConfiguracaoException("Nenhum compartilhamento configurado em FILES_SHARE_PATHS.")

    def raizes_do_servidor(self, caminho: str) -> list[Raiz]:
        """Raízes liberadas quando o caminho é só //servidor; vazio nos outros casos."""
        partes = self._partes(caminho)
        if len(partes) != 1:
            return []
        return [raiz for raiz in self.raizes if raiz.servidor.lower() == partes[0].lower()]

    def resolver(self, caminho: str) -> Destino:
        partes = self._partes(caminho)
        do_servidor = self.raizes_do_servidor(caminho)
        if do_servidor:
            return Destino(do_servidor[0], ())
        # A raiz mais específica vence quando uma está dentro da outra.
        for raiz in sorted(self.raizes, key=lambda item: len(item.partes), reverse=True):
            tamanho = len(raiz.partes)
            if [parte.lower() for parte in partes[:tamanho]] == [parte.lower() for parte in raiz.partes]:
                return Destino(raiz, tuple(validar_nome(parte) for parte in partes[tamanho:]))
        raise PortalException("Informe um caminho dentro de uma das raízes configuradas do compartilhamento.")

    def _ler_raiz(self, caminho: str) -> Raiz:
        partes = self._partes(caminho)
        if len(partes) < 2:
            raise ConfiguracaoException("FILES_SHARE_PATHS deve usar o formato //servidor/compartilhamento.")
        return Raiz(tuple(partes))

    def _partes(self, caminho: str) -> list[str]:
        return [parte for parte in caminho.strip().replace("\\", "/").split("/") if parte]
