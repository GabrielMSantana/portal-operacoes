import logging
import smtplib
from contextlib import nullcontext
from datetime import date
from types import SimpleNamespace

import ldap3
import pytest

from src.config.settings import ConfigLdap, ConfigSmtp
from src.domain.entities.arquivo_recebido import AnexoEmail
from src.infrastructure.diretorio.ldap import DiretorioLdap
from src.infrastructure.logger.logger_config import DailyFileHandler
from src.infrastructure.mail.smtp import EnviadorSmtp
from src.shared.exception import IntegracaoException

SMTP = ConfigSmtp("srv", 465, "robo@example.com", "senha-smtp")


def test_smtp_autentica_por_ssl_e_envia(monkeypatch):
    chamadas = []

    class SmtpFalso:
        def __init__(self, host, porta, timeout, context):
            chamadas.append(("conectar", host, porta, timeout, context.check_hostname))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def login(self, usuario, senha):
            chamadas.append(("login", usuario, senha))

        def send_message(self, mensagem):
            chamadas.append(("enviar", mensagem))

    monkeypatch.setattr(smtplib, "SMTP_SSL", SmtpFalso)

    anexos = [AnexoEmail("ata.pdf", b"%PDF", "application/pdf"), AnexoEmail("msg.eml", b"x", "message/rfc822")]
    EnviadorSmtp(SMTP).enviar_html(["a@example.com", "b@example.com"], "Ata: reunião", "<p>Olá</p>", anexos)

    conectar, login, (_, mensagem) = chamadas
    assert conectar == ("conectar", "srv", 465, 30, True)
    assert login == ("login", "robo@example.com", "senha-smtp")
    assert (mensagem["To"], mensagem["Subject"]) == ("a@example.com, b@example.com", "Ata: reunião")
    assert [anexo.get_filename() for anexo in mensagem.iter_attachments()] == ["ata.pdf", "msg.eml"]


def test_falha_de_smtp_nao_expoe_a_causa(monkeypatch):
    def recusar(*_, **__):
        raise smtplib.SMTPAuthenticationError(535, b"senha-smtp recusada")

    monkeypatch.setattr(smtplib, "SMTP_SSL", recusar)

    with pytest.raises(IntegracaoException) as erro:
        EnviadorSmtp(SMTP).enviar_html(["a@example.com"], "x", "x")

    assert "senha-smtp" not in erro.value.message
    assert "senha-smtp" not in repr(SMTP)


def _diretorio(monkeypatch, entradas):
    buscas = []

    def buscar(**argumentos):
        buscas.append(argumentos)
        return iter(entradas)

    conexao = SimpleNamespace(extend=SimpleNamespace(standard=SimpleNamespace(paged_search=buscar)))
    diretorio = DiretorioLdap(ConfigLdap("srv", "DC=exemplo,DC=local", "robo", "x", "employeeID"))
    monkeypatch.setattr(diretorio, "_conectar", lambda: nullcontext(conexao))
    return diretorio, buscas


def test_diretorio_le_so_contas_ativas_e_normaliza(monkeypatch):
    pessoa = {
        "sAMAccountName": "nova.demo",
        "displayName": "Nadia  Novata",
        "title": "Analista Financeiro",
        "department": ["Financeiro"],
        "company": [],
        "mail": "Nova.Demo@Example.com",
        "employeeID": "0.000.000-06",
    }
    entradas = [{"type": "searchResEntry", "attributes": pessoa}, {"type": "searchResRef", "uri": ["ldap://outro"]}]
    diretorio, buscas = _diretorio(monkeypatch, entradas)

    (colaborador,) = diretorio.listar_colaboradores_ativos()

    assert (colaborador.login, colaborador.nome, colaborador.cpf) == ("NOVA.DEMO", "NADIA NOVATA", "00000000006")
    assert (colaborador.desc_funcao, colaborador.centro_custo) == ("ANALISTA FINANCEIRO", "FINANCEIRO")
    assert (colaborador.centro_custo_2, colaborador.email) == ("", "nova.demo@example.com")
    assert "803:=2" in buscas[0]["search_filter"]
    assert buscas[0]["paged_size"] == 500


def test_diretorio_conecta_por_ldaps_somente_leitura(monkeypatch):
    criados = {}
    monkeypatch.setattr(ldap3, "Server", lambda *args, **opcoes: criados.setdefault("servidor", opcoes))
    monkeypatch.setattr(ldap3, "Connection", lambda *args, **opcoes: criados.setdefault("conexao", opcoes))

    DiretorioLdap(ConfigLdap("srv", "DC=x", "robo", "x"))._conectar()

    assert criados["servidor"]["use_ssl"] is True
    assert criados["conexao"]["read_only"] is True


def test_diretorio_fora_do_ar(monkeypatch):
    diretorio, _ = _diretorio(monkeypatch, [])

    def falhar():
        raise ldap3.core.exceptions.LDAPSocketOpenError("srv recusou")

    monkeypatch.setattr(diretorio, "_conectar", falhar)

    with pytest.raises(IntegracaoException):
        diretorio.listar_colaboradores_ativos()


def test_log_troca_de_arquivo_por_dia_e_apaga_os_antigos(tmp_path, monkeypatch):
    hoje = [date(2026, 1, 10)]
    monkeypatch.setattr(DailyFileHandler, "_hoje", lambda self: hoje[0])
    for nome in ("portal-2026-01-01.log", "portal-2026-01-08.log", "portal-notas.log"):
        (tmp_path / nome).write_text("x")
    handler = DailyFileHandler(tmp_path)
    registro = logging.LogRecord("portal", logging.INFO, "", 0, "mensagem", None, None)

    handler.handle(registro)
    hoje[0] = date(2026, 1, 11)
    handler.handle(registro)
    handler.close()

    assert {arquivo.name for arquivo in tmp_path.iterdir()} == {
        "portal-2026-01-08.log",
        "portal-2026-01-10.log",
        "portal-2026-01-11.log",
        "portal-notas.log",
    }
    assert (tmp_path / "portal-2026-01-11.log").read_text(encoding="utf-8") == "mensagem\n"


def test_log_da_requisicao_nao_aceita_quebra_de_linha(api, caplog):
    with caplog.at_level(logging.INFO, logger="portal.http"):
        api.get("/api/x%0aINFO%20forjado")

    assert "rota=/api/x%0AINFO%20forjado" in caplog.text


def test_verificacao_da_demo_termina_sem_falhas(tmp_path, capsys):
    from src.demo.verificacao import verificar

    assert verificar(tmp_path / "demo") == 0

    saida = capsys.readouterr().out
    assert saida.rstrip().endswith("tudo certo.")
    assert "FALHOU" not in saida
