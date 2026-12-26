from dataclasses import dataclass, field


@dataclass
class AuthenticatedUser:
    nm_login: str
    nm_colaborador: str
    nu_cpf_colaborador: str
    nm_funcao: str
    desc_funcao: str
    centro_custo: str
    email: str | None
    status: int
    grupos: list[str]
    host: str
    session_key: str


@dataclass
class GrupoPortal:
    id_grupo: int
    nm_grupo: str


@dataclass
class UsuarioPortal:
    id_usuario: int
    nm_login: str
    nm_colaborador: str
    nu_cpf_colaborador: str
    nm_funcao: str
    centro_custo: str
    email: str | None
    status: str
    grupos: list[str] = field(default_factory=list)
