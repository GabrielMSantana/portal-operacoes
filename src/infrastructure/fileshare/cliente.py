import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import PurePosixPath
from typing import Protocol

from src.domain.entities.arquivo import ArquivoCompartilhado, ItemCompartilhado
from src.infrastructure.fileshare.caminhos import Destino, ResolvedorCaminhos, nome_enviado
from src.shared.exception import IntegracaoException, NaoEncontradoException, PortalException

logger = logging.getLogger("portal.arquivos")

FORMATO_DATA = "%d/%m/%Y %H:%M"
# Pastas que o Windows cria na raiz de um disco compartilhado inteiro.
PASTAS_DE_SISTEMA = {
    "$RECYCLE.BIN", "SYSTEM VOLUME INFORMATION", "PROGRAM FILES", "PROGRAM FILES (X86)", "PROGRAMDATA", "WINDOWS",
    "PERFLOGS", "RECOVERY", "BOOT", "EFI", "MSOCACHE", "DOCUME~1", "DOCUMENTS AND SETTINGS", "PAGEFILE.SYS",
    "HIBERFIL.SYS", "SWAPFILE.SYS", "DUMPSTACK.LOG.TMP", "BOOTMGR",
}  # fmt: skip


@dataclass(frozen=True)
class Entrada:
    nome: str
    pasta: bool
    modificado_em: datetime
    tamanho: int
    oculto: bool = False


class SistemaArquivos(Protocol):
    """Operações de disco. Implementado com SMB na produção e com uma pasta local na demo."""

    def listar(self, destino: Destino) -> list[Entrada]:
        """Itens diretos da pasta, sem os links."""

    def consultar(self, destino: Destino) -> Entrada:
        """Lança FileNotFoundError se não existir ou se algum trecho for um link."""

    def gravar(self, destino: Destino, conteudo: bytes) -> None: ...

    def ler(self, destino: Destino) -> bytes: ...


class ClienteCompartilhamento:
    """Regras de navegação iguais para qualquer sistema de arquivos. Não guarda estado entre requisições."""

    def __init__(self, caminhos: ResolvedorCaminhos, sistema: SistemaArquivos) -> None:
        self.caminhos = caminhos
        self.sistema = sistema

    def listar(self, caminho: str) -> list[ArquivoCompartilhado]:
        destino = self.caminhos.resolver(caminho)
        with self._traduzir_erros("listar os arquivos", destino):
            entrada = self.sistema.consultar(destino)
            if not entrada.pasta:
                return [self._montar_arquivo(destino, entrada)]
            arquivos = [self._montar_arquivo(item, dados) for item, dados in self._percorrer(destino)]
        return sorted(arquivos, key=lambda item: (item.pasta.lower(), item.nome.lower()))

    def navegar(self, caminho: str) -> tuple[str, list[ItemCompartilhado]]:
        raizes = self.caminhos.raizes_do_servidor(caminho)
        if raizes:
            itens = [
                ItemCompartilhado("/".join(raiz.partes[1:]), raiz.caminho, "pasta", None, None) for raiz in raizes
            ]
            return f"//{raizes[0].servidor}", sorted(itens, key=lambda item: item.nome.lower())

        destino = self.caminhos.resolver(caminho)
        with self._traduzir_erros("navegar no compartilhamento", destino):
            entrada = self.sistema.consultar(destino)
            if not entrada.pasta:
                return destino.caminho, [self._montar_item(destino, entrada)]
            itens = [self._montar_item(item, dados) for item, dados in self._itens_visiveis(destino)]
        return destino.caminho, sorted(itens, key=lambda item: (item.tipo != "pasta", item.nome.lower()))

    def resolver_destinos(self, nomes: list[str], destino: str) -> list[str]:
        alvo = self.caminhos.resolver(destino)
        if self._aponta_para_arquivo(alvo):
            if len(nomes) != 1:
                raise PortalException("Ao informar o caminho completo de um arquivo, envie apenas um arquivo por vez.")
            return [alvo.caminho]
        destinos = [alvo.filho(nome_enviado(nome)).caminho for nome in nomes]
        if len({item.lower() for item in destinos}) != len(destinos):
            raise PortalException("Há arquivos com o mesmo nome no envio.")
        return destinos

    def salvar(self, caminho_arquivo: str, conteudo: bytes) -> ArquivoCompartilhado:
        destino = self.caminhos.resolver(caminho_arquivo)
        with self._traduzir_erros("salvar os arquivos", destino):
            self.sistema.gravar(destino, conteudo)
            return self._montar_arquivo(destino, self.sistema.consultar(destino))

    def ler(self, caminho_arquivo: str) -> tuple[str, bytes]:
        destino = self.caminhos.resolver(caminho_arquivo)
        with self._traduzir_erros("ler o arquivo", destino):
            if self.sistema.consultar(destino).pasta:
                raise PortalException("Informe o caminho de um arquivo para baixar.")
            return destino.caminho, self.sistema.ler(destino)

    def _aponta_para_arquivo(self, destino: Destino) -> bool:
        """Tem extensão e não é uma pasta que já existe (uma pasta pode se chamar `v1.2`)."""
        if not destino.relativo or not PurePosixPath(destino.nome).suffix:
            return False
        with self._traduzir_erros("consultar o destino", destino):
            try:
                return not self.sistema.consultar(destino).pasta
            except FileNotFoundError:
                return True

    def _percorrer(self, destino: Destino) -> Iterator[tuple[Destino, Entrada]]:
        pendentes = [destino]
        while pendentes:
            for item, entrada in self._itens_visiveis(pendentes.pop()):
                if entrada.pasta:
                    pendentes.append(item)
                else:
                    yield item, entrada

    def _itens_visiveis(self, destino: Destino) -> Iterator[tuple[Destino, Entrada]]:
        disco_inteiro = len(destino.raiz.compartilhamento) == 1 and len(destino.raiz.partes) == 2
        for entrada in self.sistema.listar(destino):
            if disco_inteiro and not destino.relativo and self._item_de_sistema(entrada):
                continue
            yield Destino(destino.raiz, (*destino.relativo, entrada.nome)), entrada

    def _item_de_sistema(self, entrada: Entrada) -> bool:
        nome = entrada.nome.upper()
        return nome in PASTAS_DE_SISTEMA or entrada.oculto or (entrada.pasta and nome.startswith("$"))

    def _montar_arquivo(self, destino: Destino, entrada: Entrada) -> ArquivoCompartilhado:
        nome = PurePosixPath(entrada.nome)
        return ArquivoCompartilhado(
            nome=nome.stem,
            extensao=nome.suffix,
            pasta="/".join(destino.relativo[:-1]),
            caminho_arquivo=destino.caminho_relativo,
            data_modificacao=entrada.modificado_em.strftime(FORMATO_DATA),
            tamanho_bytes=entrada.tamanho,
        )

    def _montar_item(self, destino: Destino, entrada: Entrada) -> ItemCompartilhado:
        return ItemCompartilhado(
            nome=entrada.nome,
            caminho=destino.caminho,
            tipo="pasta" if entrada.pasta else "arquivo",
            data_modificacao=entrada.modificado_em.strftime(FORMATO_DATA),
            tamanho_bytes=None if entrada.pasta else entrada.tamanho,
        )

    @contextmanager
    def _traduzir_erros(self, acao: str, destino: Destino) -> Iterator[None]:
        try:
            yield
        except PortalException:
            raise
        except (FileNotFoundError, NotADirectoryError) as exc:
            raise NaoEncontradoException("Caminho não encontrado no compartilhamento.") from exc
        except Exception as exc:
            logger.exception("Falha ao %s. destino=%s", acao, destino.caminho)
            raise IntegracaoException(f"Falha ao {acao}.") from exc
