from pydantic import BaseModel


class CarteiraFiltroResponse(BaseModel):
    id: int
    nome: str


class FiltrosEmailResponse(BaseModel):
    carteiras: list[CarteiraFiltroResponse]
    grupos: list[str]
    canais: list[str]
    status: list[str]


class ResumoEmailResponse(BaseModel):
    total_envios: int
    taxa_sucesso_pct: float
    taxa_erro_pct: float
    tempo_medio_envio: float


class EnviosDiaResponse(BaseModel):
    dia: str
    total_envios: int


class EnviosPeriodoResponse(BaseModel):
    periodo: str
    total_envios: int


class EnviosCarteiraResponse(BaseModel):
    carteira: str
    total_envios: int


class EnviosGrupoResponse(BaseModel):
    grupo: str
    total_envios: int


class EnviosCanalResponse(BaseModel):
    canal: str
    total_envios: int


class StatusEnvioResponse(BaseModel):
    status: str
    total: int


class TemplateEnvioResponse(BaseModel):
    id_template: str
    total_envios: int


class DetalheEnvioResponse(BaseModel):
    id: int
    id_cliente: int
    id_cedente: int
    nm_carteira: str
    grupo: str
    canal: str
    email_cliente: str
    email_empresa: str
    id_template: str
    variaveis_json: str
    status: str
    dt_inclusao: str
    dt_envio: str


class DashboardEmailResponse(BaseModel):
    resumo: ResumoEmailResponse
    envios_por_dia: list[EnviosDiaResponse]
    envios_por_semana: list[EnviosPeriodoResponse]
    envios_por_mes: list[EnviosPeriodoResponse]
    envios_por_carteira: list[EnviosCarteiraResponse]
    envios_por_grupo: list[EnviosGrupoResponse]
    envios_por_canal: list[EnviosCanalResponse]
    status: list[StatusEnvioResponse]
    templates: list[TemplateEnvioResponse]
    detalhes: list[DetalheEnvioResponse]
