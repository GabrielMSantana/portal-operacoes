"""Configuração por variável de ambiente.

Cada bloco só é lido quando o recurso é montado: a demo não exige SQL Server, LDAP,
SMB nem SMTP, e a produção falha na subida (não na primeira requisição) se faltar algo.
"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from src.shared.exception import ConfiguracaoException

TAMANHO_MINIMO_SEGREDO = 32


@dataclass(frozen=True)
class ConfigSeguranca:
    segredo_jwt: str
    horas_expiracao_token: int = 8
    minutos_inatividade: int = 30
    tentativas_login: int = 5
    minutos_bloqueio: int = 5


@dataclass(frozen=True)
class ConfigApi:
    host: str = "localhost"
    porta: int = 8000
    origens_cors: tuple[str, ...] = ()
    docs_ativas: bool = False
    limite_requisicao_mb: int = 250
    pasta_frontend: str = "frontend/dist"


@dataclass(frozen=True)
class ConfigNegocio:
    dominios_email: tuple[str, ...]
    destinatarios_ata: str = ""
    minutos_sincronizacao: int = 0


@dataclass(frozen=True)
class ConfigSqlServer:
    host: str
    banco: str
    usuario: str
    senha: str = field(repr=False)
    driver: str = "ODBC Driver 18 for SQL Server"
    confiar_certificado: bool = False


@dataclass(frozen=True)
class ConfigLdap:
    servidor: str
    base: str
    usuario: str
    senha: str = field(repr=False)
    atributo_cpf: str = "description"


@dataclass(frozen=True)
class ConfigArquivos:
    raizes: tuple[str, ...]
    usuario: str = ""
    senha: str = field(default="", repr=False)


@dataclass(frozen=True)
class ConfigSmtp:
    host: str
    porta: int
    usuario: str
    senha: str = field(repr=False)


def carregar_env() -> None:
    load_dotenv()


def _texto(nome: str, padrao: str = "") -> str:
    return (os.getenv(nome) or padrao).strip()


def _obrigatorio(nome: str) -> str:
    valor = _texto(nome)
    if not valor:
        raise ConfiguracaoException(f"Variável de ambiente obrigatória não definida: {nome}")
    return valor


def _inteiro(nome: str, padrao: int, minimo: int = 1) -> int:
    texto = _texto(nome, str(padrao))
    try:
        valor = int(texto)
    except ValueError as exc:
        raise ConfiguracaoException(f"Variável {nome} deve ser um número inteiro.") from exc
    if valor < minimo:
        raise ConfiguracaoException(f"Variável {nome} deve ser maior ou igual a {minimo}.")
    return valor


def _booleano(nome: str) -> bool:
    return _texto(nome).lower() in {"1", "true", "sim", "yes"}


def _lista(nome: str, separador: str = ",") -> tuple[str, ...]:
    return tuple(item.strip() for item in _texto(nome).split(separador) if item.strip())


def carregar_seguranca() -> ConfigSeguranca:
    segredo = _obrigatorio("JWT_SECRET_KEY")
    if len(segredo) < TAMANHO_MINIMO_SEGREDO:
        raise ConfiguracaoException(f"JWT_SECRET_KEY deve ter pelo menos {TAMANHO_MINIMO_SEGREDO} caracteres.")
    return ConfigSeguranca(
        segredo_jwt=segredo,
        horas_expiracao_token=_inteiro("JWT_EXPIRACAO_HORAS", 8),
        minutos_inatividade=_inteiro("SESSION_IDLE_TIMEOUT_MINUTES", 30),
        tentativas_login=_inteiro("LOGIN_TENTATIVAS", 5),
        minutos_bloqueio=_inteiro("LOGIN_BLOQUEIO_MINUTOS", 5),
    )


def carregar_api(docs_ativas: bool | None = None) -> ConfigApi:
    origens = _lista("CORS_ORIGENS")
    if "*" in origens:
        raise ConfiguracaoException("CORS_ORIGENS não aceita '*'. Informe as origens do frontend.")
    return ConfigApi(
        host=_texto("API_HOST", "localhost"),
        porta=_inteiro("API_PORTA", 8000),
        origens_cors=origens,
        docs_ativas=_booleano("API_DOCS") if docs_ativas is None else docs_ativas,
        limite_requisicao_mb=_inteiro("LIMITE_REQUISICAO_MB", 250),
    )


def carregar_negocio() -> ConfigNegocio:
    _obrigatorio("EMAIL_DOMINIOS_PERMITIDOS")
    return ConfigNegocio(
        dominios_email=tuple(dominio.lower() for dominio in _lista("EMAIL_DOMINIOS_PERMITIDOS")),
        destinatarios_ata=_texto("AGENDA_ATA_EMAIL_DESTINATARIOS"),
        minutos_sincronizacao=_inteiro("USUARIOS_SYNC_MINUTES", 60, minimo=0),
    )


def carregar_sqlserver() -> ConfigSqlServer:
    return ConfigSqlServer(
        host=_obrigatorio("DB_SERVER"),
        banco=_obrigatorio("DB_NAME"),
        usuario=_obrigatorio("DB_USER"),
        senha=_obrigatorio("DB_PASSWORD"),
        driver=_texto("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
        confiar_certificado=_booleano("DB_TRUST_CERTIFICATE"),
    )


def carregar_ldap() -> ConfigLdap:
    return ConfigLdap(
        servidor=_obrigatorio("LDAP_SERVER"),
        base=_obrigatorio("LDAP_BASE_DN"),
        usuario=_obrigatorio("LDAP_USER"),
        senha=_obrigatorio("LDAP_PASSWORD"),
        atributo_cpf=_texto("LDAP_ATRIBUTO_CPF", "description"),
    )


def carregar_arquivos() -> ConfigArquivos:
    _obrigatorio("FILES_SHARE_PATHS")
    return ConfigArquivos(
        raizes=_lista("FILES_SHARE_PATHS", separador=";"),
        usuario=_texto("FILES_SHARE_USER"),
        senha=_texto("FILES_SHARE_PASSWORD"),
    )


def carregar_smtp() -> ConfigSmtp:
    return ConfigSmtp(
        host=_obrigatorio("EMAIL_SMTP_HOST"),
        porta=_inteiro("EMAIL_SMTP_PORT", 465),
        usuario=_obrigatorio("EMAIL_USER"),
        senha=_obrigatorio("EMAIL_PASSWORD"),
    )


def navegador_pdf() -> str:
    """`auto` procura Chrome/Edge/Chromium; `nunca` usa o gerador em Python; ou o caminho do executável."""
    return _texto("PDF_NAVEGADOR", "auto")
