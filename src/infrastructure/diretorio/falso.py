from src.domain.entities.colaborador_ativo import ColaboradorAtivo


class DiretorioFalso:
    """Diretório em memória da demo e dos testes."""

    def __init__(self, colaboradores: list[ColaboradorAtivo]) -> None:
        self.colaboradores = colaboradores

    def listar_colaboradores_ativos(self) -> list[ColaboradorAtivo]:
        return list(self.colaboradores)
