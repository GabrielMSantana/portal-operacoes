import pytest
from fastapi.testclient import TestClient

from src.app import criar_app
from src.config import settings
from src.config.settings import ConfigApi
from src.shared.exception import ConfiguracaoException, IntegracaoException

ORIGEM = "http://localhost:5173"


def _cliente(ambiente, **config):
    return TestClient(criar_app(ambiente.container, ConfigApi(**config)), raise_server_exceptions=False)


def test_status(api):
    assert api.get("/api/status").json() == {"status": "online", "aplicacao": "portal-operacoes"}


def test_toda_resposta_leva_cabecalhos_de_seguranca(api):
    cabecalhos = api.get("/api/status").headers

    assert cabecalhos["X-Content-Type-Options"] == "nosniff"
    assert cabecalhos["X-Frame-Options"] == "DENY"
    assert cabecalhos["Cache-Control"] == "no-store"
    assert "X-Request-ID" in cabecalhos


def test_erros_tem_o_mesmo_formato(api, entrar):
    invalido = api.post("/api/auth/login", json={"username": "a", "password": ["segredo"]})
    assert invalido.status_code == 422
    assert set(invalido.json()) == {"status", "mensagem", "detail"}
    assert "segredo" not in invalido.text  # a validação não devolve o que foi digitado

    assert api.get("/api/nao-existe").json() == {"status": "erro", "mensagem": "Endereço não encontrado."}
    assert api.put("/api/auth/login").status_code == 405
    assert api.get("/api/chamados").json() == {"status": "erro", "mensagem": "Autenticação obrigatória."}


@pytest.mark.parametrize(
    ("erro", "situacao"), [(IntegracaoException("senha do SMB inválida"), 502), (RuntimeError("tabela X"), 500)]
)
def test_erro_interno_nao_vaza_detalhe(api, entrar, ambiente, monkeypatch, erro, situacao):
    def falhar(*_):
        raise erro

    cabecalho = entrar("admin.demo")
    monkeypatch.setattr(ambiente.container.agenda.repository, "listar", falhar)

    resposta = api.get("/api/agenda/notas", headers=cabecalho)

    assert resposta.status_code == situacao
    assert resposta.json()["mensagem"].startswith("Ocorreu um erro interno")


def test_cors_so_para_origens_configuradas(ambiente):
    api = _cliente(ambiente, origens_cors=(ORIGEM,))

    liberada = api.get("/api/status", headers={"Origin": ORIGEM}).headers
    outra = api.get("/api/status", headers={"Origin": "http://malicioso.example"}).headers

    assert liberada["Access-Control-Allow-Origin"] == ORIGEM
    assert "Access-Control-Allow-Credentials" not in liberada
    assert "Access-Control-Allow-Origin" not in outra


def test_corpo_grande_demais_e_recusado_com_ou_sem_tamanho_declarado(ambiente):
    api = _cliente(ambiente, limite_requisicao_mb=1)
    grande = b" " * (1024 * 1024 + 1)

    declarado = api.post("/api/auth/login", content=grande)
    em_partes = api.post(
        "/api/auth/login", content=iter([grande, b"x"]), headers={"Content-Type": "application/json"}
    )

    for resposta in (declarado, em_partes):
        assert resposta.status_code == 413
        assert resposta.json()["mensagem"] == "O envio excede o tamanho permitido."


def test_documentacao_so_aparece_quando_ligada(ambiente):
    assert _cliente(ambiente).get("/api/docs").status_code == 404
    assert _cliente(ambiente, docs_ativas=True).get("/api/docs").status_code == 200


def test_frontend_compilado_e_servido_sem_expor_outros_arquivos(ambiente, tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<div id=root>")
    (dist / "app.js").write_text("js")
    (tmp_path / ".env").write_text("SEGREDO")
    api = _cliente(ambiente, pasta_frontend=str(dist))

    assert api.get("/").text == api.get("/chamados").text == "<div id=root>"
    assert api.get("/app.js").text == "js"
    assert api.get("/sumiu.js").status_code == 404
    assert api.get("/api/sumiu").status_code == 404
    for caminho in ("/..%2f.env", "/%2e%2e/.env", "/..%5c.env"):
        assert "SEGREDO" not in api.get(caminho).text


def test_sincronizacao_periodica_roda_com_a_api(ambiente):
    from time import monotonic, sleep

    with TestClient(criar_app(ambiente.container, ConfigApi(), minutos_sincronizacao=60)):
        limite = monotonic() + 5
        while monotonic() < limite:
            criada = ambiente.banco.buscar_um("SELECT ID FROM portal_TB_USUARIO WHERE NM_LOGIN = 'NOVA.DEMO'")
            if criada:
                break
            sleep(0.01)

    assert criada


@pytest.mark.parametrize("segredo", ["", "curto"])
def test_producao_nao_sobe_sem_segredo_forte(monkeypatch, segredo):
    monkeypatch.setenv("JWT_SECRET_KEY", segredo)

    with pytest.raises(ConfiguracaoException):
        settings.carregar_seguranca()


def test_cors_aberto_e_recusado(monkeypatch):
    monkeypatch.setenv("CORS_ORIGENS", "http://localhost:5173, *")

    with pytest.raises(ConfiguracaoException):
        settings.carregar_api()


def test_numero_invalido_no_ambiente_tem_mensagem_clara(monkeypatch):
    monkeypatch.setenv("API_PORTA", "oito mil")

    with pytest.raises(ConfiguracaoException, match="API_PORTA"):
        settings.carregar_api()


def test_env_example_lista_todas_as_variaveis():
    import re
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1]
    codigo = (raiz / "src/config/settings.py").read_text(encoding="utf-8") + (raiz / "main.py").read_text(encoding="utf-8")
    usadas = set(re.findall(r'(?:_texto|_obrigatorio|_inteiro|_booleano|_lista|getenv)\("(\w+)"', codigo))
    exemplo = (raiz / ".env.example").read_text(encoding="utf-8")

    assert usadas == set(re.findall(r"^(\w+)=", exemplo, re.MULTILINE))


def test_producao_e_montada_com_as_implementacoes_reais(monkeypatch):
    from src.bootstrap import montar_producao

    variaveis = {
        "JWT_SECRET_KEY": "x" * 48,
        "DB_SERVER": "srv",
        "DB_NAME": "banco",
        "DB_USER": "robo",
        "DB_PASSWORD": "x",
        "LDAP_SERVER": "srv",
        "LDAP_BASE_DN": "DC=exemplo,DC=local",
        "LDAP_USER": "robo",
        "LDAP_PASSWORD": "x",
        "FILES_SHARE_PATHS": "//srv/dados;//srv/outros",
        "EMAIL_SMTP_HOST": "srv",
        "EMAIL_USER": "robo@example.com",
        "EMAIL_PASSWORD": "x",
        "EMAIL_DOMINIOS_PERMITIDOS": "Example.com, exemplo.test",
        "PDF_NAVEGADOR": "nunca",
    }
    for nome, valor in variaveis.items():
        monkeypatch.setenv(nome, valor)

    container = montar_producao(settings.carregar_negocio())

    assert type(container.auth.repository.banco).__name__ == "BancoSqlServer"
    assert type(container.sincronizacao.diretorio).__name__ == "DiretorioLdap"
    assert type(container.agenda.email_service).__name__ == "EnviadorSmtp"
    assert type(container.arquivos.client.sistema).__name__ == "SistemaArquivosSmb"
    assert container.gestao_usuarios.dominios_email == {"example.com", "exemplo.test"}


def test_demo_nao_carrega_os_drivers_de_producao():
    import subprocess
    import sys

    codigo = (
        "import sys, src.app, src.demo.ambiente; "
        "print([nome for nome in ('pyodbc', 'ldap3', 'smbclient') if nome in sys.modules])"
    )
    resultado = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, check=True)

    assert resultado.stdout.strip() == "[]"
