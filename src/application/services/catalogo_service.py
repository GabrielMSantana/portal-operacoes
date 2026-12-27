from collections.abc import Mapping
from typing import Any

from src.application.ports.chamados import CatalogoRepository
from src.shared.exception import NaoEncontradoException, PortalException


class CatalogoService:
    """Regras comuns aos três catálogos dos chamados: áreas, plataformas e tipos de solicitação."""

    def __init__(self, repository: CatalogoRepository, campos: Mapping[str, str], nao_encontrado: str) -> None:
        self.repository = repository
        self.campos = campos
        self.nao_encontrado = nao_encontrado

    def listar(self) -> list[dict[str, Any]]:
        return self.repository.listar()

    def buscar(self, item_id: int) -> dict[str, Any]:
        item = self.repository.buscar(item_id)
        if not item:
            raise NaoEncontradoException(self.nao_encontrado)
        return item

    def criar(self, valores: Mapping[str, object]) -> dict[str, Any]:
        dados = {campo: self._texto_obrigatorio(valores.get(campo), rotulo) for campo, rotulo in self.campos.items()}
        return self.buscar(self.repository.criar(dados))

    def atualizar(self, item_id: int, valores: Mapping[str, object]) -> dict[str, Any]:
        dados = {
            campo: self._texto_obrigatorio(valores[campo], rotulo)
            for campo, rotulo in self.campos.items()
            if valores.get(campo) is not None
        }
        if not dados:
            raise PortalException("Nenhum campo válido foi enviado para atualização.")
        if not self.repository.atualizar(item_id, dados):
            raise NaoEncontradoException(self.nao_encontrado)
        return self.buscar(item_id)

    def excluir(self, item_id: int) -> None:
        if not self.repository.excluir(item_id):
            raise NaoEncontradoException(self.nao_encontrado)

    def _texto_obrigatorio(self, valor: object, rotulo: str) -> str:
        texto = str(valor or "").strip()
        if not texto:
            raise PortalException(f"{rotulo} é obrigatório.")
        if len(texto) > 255:
            raise PortalException(f"{rotulo} deve ter no máximo 255 caracteres.")
        return texto


def servico_areas(repository: CatalogoRepository) -> CatalogoService:
    return CatalogoService(
        repository, {"tp_area": "Tipo da área", "nm_area": "Nome da área"}, "Área não encontrada."
    )


def servico_plataformas(repository: CatalogoRepository) -> CatalogoService:
    return CatalogoService(repository, {"nm_plataforma": "Nome da plataforma"}, "Plataforma não encontrada.")


def servico_tipos_solicitacao(repository: CatalogoRepository) -> CatalogoService:
    return CatalogoService(
        repository, {"nm_tipo_solicitacao": "Nome do tipo de solicitação"}, "Tipo de solicitação não encontrado."
    )
