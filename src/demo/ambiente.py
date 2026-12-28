import secrets
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.application.ports.usuarios import ProtetorSenha
from src.bootstrap import Container, Infraestrutura, montar_container
from src.config.settings import ConfigNegocio, ConfigSeguranca
from src.demo.dados import RAIZ_ARQUIVOS, colaboradores_do_diretorio, semear_arquivos, semear_banco
from src.infrastructure.databases.sqlite import BancoSqlite
from src.infrastructure.diretorio.falso import DiretorioFalso
from src.infrastructure.fileshare.caminhos import ResolvedorCaminhos
from src.infrastructure.fileshare.cliente import ClienteCompartilhamento
from src.infrastructure.fileshare.local import SistemaArquivosLocal
from src.infrastructure.mail.pasta import EnviadorPasta
from src.infrastructure.pdf.navegador import montar_gerador_pdf
from src.infrastructure.security.protetor_senha import ProtetorSenhaScrypt
from src.shared.tempo import Relogio

# A senha da demo é pública; um custo menor só deixa a subida e os testes mais rápidos.
CUSTO_SENHA_DEMO = 2**10


@dataclass(frozen=True)
class AmbienteDemo:
    container: Container
    banco: BancoSqlite
    diretorio: DiretorioFalso
    pasta_arquivos: Path
    pasta_emails: Path


def montar_demo(
    pasta: Path,
    relogio: Relogio = datetime.now,
    navegador_pdf: str = "auto",
    senhas: ProtetorSenha | None = None,
) -> AmbienteDemo:
    """Mesma aplicação da produção, com SQLite, diretório em memória, pasta local e e-mails em arquivo.

    A pasta precisa estar vazia: os dados são sempre recriados.
    """
    senhas = senhas or ProtetorSenhaScrypt(CUSTO_SENHA_DEMO)
    banco = BancoSqlite(pasta / "portal.db")
    banco.criar_tabelas()
    semear_banco(banco, senhas, relogio())
    pasta_arquivos = pasta / "arquivos"
    semear_arquivos(pasta_arquivos, relogio())

    diretorio = DiretorioFalso(colaboradores_do_diretorio())
    infra = Infraestrutura(
        banco=banco,
        diretorio=diretorio,
        email=EnviadorPasta(pasta / "emails"),
        compartilhamento=ClienteCompartilhamento(
            ResolvedorCaminhos((RAIZ_ARQUIVOS,)), SistemaArquivosLocal(pasta_arquivos)
        ),
        gerador_pdf=montar_gerador_pdf(navegador_pdf, relogio),
        senhas=senhas,
    )
    container = montar_container(
        infra,
        ConfigSeguranca(segredo_jwt=secrets.token_urlsafe(48)),
        ConfigNegocio(dominios_email=("example.com",), destinatarios_ata="diretoria@example.com"),
        relogio,
    )
    return AmbienteDemo(container, banco, diretorio, pasta_arquivos, pasta / "emails")
