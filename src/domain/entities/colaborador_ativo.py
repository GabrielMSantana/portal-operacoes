from dataclasses import dataclass


@dataclass(frozen=True)
class ColaboradorAtivo:
    """Pessoa ativa no diretório corporativo (AD)."""

    nome: str
    cpf: str
    login: str
    nm_funcao: str
    desc_funcao: str
    id_centro_custo: str = ""
    centro_custo: str = ""
    centro_custo_2: str = ""
    email: str = ""
