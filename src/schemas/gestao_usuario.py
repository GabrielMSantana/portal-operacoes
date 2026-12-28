from pydantic import BaseModel, ConfigDict, Field


class GrupoPortalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_grupo: int
    nm_grupo: str


class AtualizarPermissoesUsuarioRequest(BaseModel):
    email_usuario: str = Field(default="", max_length=320)
    permissoes_usuario: list[str] = Field(default_factory=list, max_length=50)


class UsuarioPermissaoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    nm_login: str
    nm_colaborador: str
    nu_cpf_colaborador: str
    nm_funcao: str
    centro_custo: str
    email: str | None = None
    status: str
    grupos: list[str]
