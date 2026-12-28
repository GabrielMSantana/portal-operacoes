from pydantic import BaseModel, Field


class ChamadoResponse(BaseModel):
    id: int
    titulo: str
    descricao: str
    status: str
    prioridade: str
    criado_em: str
    atualizado_em: str
    cpf_solicitante: str
    solicitante: str
    setor_solicitante: str
    possui_evidencia: bool
    evidencia_nome: str
    evidencia_mime: str
    evidencia_tamanho: int


class ResumoChamadosResponse(BaseModel):
    total: int
    abertos: int
    em_andamento: int
    fechados: int


class ListaChamadosResponse(BaseModel):
    itens: list[ChamadoResponse]
    resumo: ResumoChamadosResponse
    modo_gestao: bool


class AtualizarChamadoRequest(BaseModel):
    status: str | None = None
    prioridade: str | None = None
    descricao: str | None = Field(default=None, max_length=100_000)


class AreaRequest(BaseModel):
    tp_area: str = Field(..., min_length=1, max_length=255)
    nm_area: str = Field(..., min_length=1, max_length=255)


class AtualizarAreaRequest(BaseModel):
    tp_area: str | None = Field(default=None, max_length=255)
    nm_area: str | None = Field(default=None, max_length=255)


class AreaResponse(BaseModel):
    id_area: int
    tp_area: str
    nm_area: str


class ListaAreasResponse(BaseModel):
    itens: list[AreaResponse]
    total: int


class PlataformaRequest(BaseModel):
    nm_plataforma: str = Field(..., min_length=1, max_length=255)


class AtualizarPlataformaRequest(BaseModel):
    nm_plataforma: str | None = Field(default=None, max_length=255)


class PlataformaResponse(BaseModel):
    id_plataforma: int
    nm_plataforma: str


class ListaPlataformasResponse(BaseModel):
    itens: list[PlataformaResponse]
    total: int


class TipoSolicitacaoRequest(BaseModel):
    nm_tipo_solicitacao: str = Field(..., min_length=1, max_length=255)


class AtualizarTipoSolicitacaoRequest(BaseModel):
    nm_tipo_solicitacao: str | None = Field(default=None, max_length=255)


class TipoSolicitacaoResponse(BaseModel):
    id_tipo_solicitacao: int
    nm_tipo_solicitacao: str


class ListaTiposSolicitacaoResponse(BaseModel):
    itens: list[TipoSolicitacaoResponse]
    total: int
