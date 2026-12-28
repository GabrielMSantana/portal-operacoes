"""Montagem da aplicação: o único lugar que sabe quais implementações estão em uso."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from src.application.ports.arquivos import CompartilhamentoArquivos
from src.application.ports.mensageria import EnviadorEmail, GeradorPdf
from src.application.ports.usuarios import DiretorioUsuarios, ProtetorSenha
from src.application.services.agenda_service import AgendaService
from src.application.services.arquivos_service import ArquivosService
from src.application.services.auth_service import AuthService
from src.application.services.catalogo_service import (
    CatalogoService,
    servico_areas,
    servico_plataformas,
    servico_tipos_solicitacao,
)
from src.application.services.chamados_service import ChamadosService
from src.application.services.gestao_usuario_service import GestaoUsuarioService
from src.application.services.painel_emails_service import CacheTemporario, PainelEmailsService
from src.application.services.recuperacao_senha_service import RecuperacaoSenhaService
from src.application.services.sincronizacao_usuarios_service import SincronizacaoUsuariosService
from src.config import settings
from src.infrastructure.databases.banco import Banco
from src.infrastructure.repositories.agenda_repository import SqlAgendaRepository
from src.infrastructure.repositories.auditoria_arquivos_repository import SqlAuditoriaArquivosRepository
from src.infrastructure.repositories.chamados_repository import (
    SqlChamadosRepository,
    repositorio_areas,
    repositorio_plataformas,
    repositorio_tipos_solicitacao,
)
from src.infrastructure.repositories.gestao_usuario_repository import SqlGestaoUsuarioRepository
from src.infrastructure.repositories.painel_emails_repository import SqlPainelEmailsRepository
from src.infrastructure.repositories.recuperacao_senha_repository import SqlRecuperacaoSenhaRepository
from src.infrastructure.repositories.sessao_repository import SqlSessaoRepository
from src.infrastructure.security.limitador import LimitadorMemoria
from src.infrastructure.security.protetor_senha import ProtetorSenhaScrypt
from src.infrastructure.security.token_service import TokenService
from src.shared.tempo import Relogio

SEGUNDOS_CACHE_PAINEL = 300
ENTRADAS_CACHE_PAINEL = 32
PEDIDOS_RECUPERACAO = 5
JANELA_RECUPERACAO = timedelta(minutes=15)


@dataclass(frozen=True)
class Infraestrutura:
    """O que muda entre a produção e a demo."""

    banco: Banco
    diretorio: DiretorioUsuarios
    email: EnviadorEmail
    compartilhamento: CompartilhamentoArquivos
    gerador_pdf: GeradorPdf
    senhas: ProtetorSenha


@dataclass(frozen=True)
class Container:
    auth: AuthService
    recuperacao_senha: RecuperacaoSenhaService
    gestao_usuarios: GestaoUsuarioService
    sincronizacao: SincronizacaoUsuariosService
    chamados: ChamadosService
    areas: CatalogoService
    plataformas: CatalogoService
    tipos_solicitacao: CatalogoService
    agenda: AgendaService
    arquivos: ArquivosService
    painel_emails: PainelEmailsService


def montar_container(
    infra: Infraestrutura,
    seguranca: settings.ConfigSeguranca,
    negocio: settings.ConfigNegocio,
    relogio: Relogio = datetime.now,
) -> Container:
    banco = infra.banco
    tokens = TokenService(seguranca.segredo_jwt, seguranca.horas_expiracao_token, relogio)
    usuarios = SqlGestaoUsuarioRepository(banco)
    return Container(
        auth=AuthService(
            SqlSessaoRepository(banco),
            tokens,
            infra.senhas,
            LimitadorMemoria(seguranca.tentativas_login, timedelta(minutes=seguranca.minutos_bloqueio), relogio),
            relogio,
            seguranca.minutos_inatividade,
        ),
        recuperacao_senha=RecuperacaoSenhaService(
            SqlRecuperacaoSenhaRepository(banco),
            infra.email,
            tokens,
            infra.senhas,
            LimitadorMemoria(PEDIDOS_RECUPERACAO, JANELA_RECUPERACAO, relogio),
            relogio,
        ),
        gestao_usuarios=GestaoUsuarioService(usuarios, infra.senhas, relogio, negocio.dominios_email),
        sincronizacao=SincronizacaoUsuariosService(usuarios, infra.diretorio, infra.senhas, relogio),
        chamados=ChamadosService(SqlChamadosRepository(banco), relogio),
        areas=servico_areas(repositorio_areas(banco)),
        plataformas=servico_plataformas(repositorio_plataformas(banco)),
        tipos_solicitacao=servico_tipos_solicitacao(repositorio_tipos_solicitacao(banco)),
        agenda=AgendaService(
            SqlAgendaRepository(banco), infra.email, infra.gerador_pdf, relogio, negocio.destinatarios_ata
        ),
        arquivos=ArquivosService(infra.compartilhamento, SqlAuditoriaArquivosRepository(banco), relogio),
        painel_emails=PainelEmailsService(
            SqlPainelEmailsRepository(banco), CacheTemporario(SEGUNDOS_CACHE_PAINEL, ENTRADAS_CACHE_PAINEL), relogio
        ),
    )


def montar_producao(negocio: settings.ConfigNegocio) -> Container:
    """Falha aqui, na subida, se faltar alguma variável de ambiente."""
    # Importados aqui porque puxam pyodbc, ldap3 e smbprotocol, que a demo e os testes não usam.
    from src.infrastructure.databases.sqlserver import BancoSqlServer
    from src.infrastructure.diretorio.ldap import DiretorioLdap
    from src.infrastructure.fileshare.caminhos import ResolvedorCaminhos
    from src.infrastructure.fileshare.cliente import ClienteCompartilhamento
    from src.infrastructure.fileshare.smb import SistemaArquivosSmb
    from src.infrastructure.mail.smtp import EnviadorSmtp
    from src.infrastructure.pdf.navegador import montar_gerador_pdf

    seguranca = settings.carregar_seguranca()
    config_arquivos = settings.carregar_arquivos()
    infra = Infraestrutura(
        banco=BancoSqlServer(settings.carregar_sqlserver()),
        diretorio=DiretorioLdap(settings.carregar_ldap()),
        email=EnviadorSmtp(settings.carregar_smtp()),
        compartilhamento=ClienteCompartilhamento(
            ResolvedorCaminhos(config_arquivos.raizes), SistemaArquivosSmb(config_arquivos)
        ),
        gerador_pdf=montar_gerador_pdf(settings.navegador_pdf(), datetime.now),
        senhas=ProtetorSenhaScrypt(),
    )
    return montar_container(infra, seguranca, negocio)
