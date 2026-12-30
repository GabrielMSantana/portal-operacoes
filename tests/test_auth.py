import jwt
import pytest

from src.infrastructure.security.limitador import LimitadorMemoria
from src.infrastructure.security.protetor_senha import ProtetorSenhaScrypt
from src.infrastructure.security.token_service import TokenService
from src.shared.exception import ConfiguracaoException, MuitasTentativasException, PortalException

SEGREDO = "segredo-de-teste-com-mais-de-32-caracteres"


def test_login_devolve_usuario_e_grupos(api):
    resposta = api.post("/api/auth/login", json={"username": " admin.demo ", "password": "demo1234"})

    corpo = resposta.json()
    assert resposta.status_code == 200
    assert set(corpo) == {"status", "mensagem", "token", "usuario"}
    assert corpo["usuario"] == {
        "nm_login": "ADMIN.DEMO",
        "nm_colaborador": "ADRIANA MODELO",
        "nu_cpf_colaborador": "00000000001",
        "nm_funcao": "ANALISTA DE SISTEMAS",
        "desc_funcao": "ANALISTA DE SISTEMAS",
        "centro_custo": "DESENVOLVIMENTO",
        "email": "admin.demo@example.com",
        "status": 1,
        "grupos": ["ADMINISTRADORES DE SISTEMA"],
    }


def test_token_so_identifica_a_sessao(entrar):
    token = entrar("admin.demo")["Authorization"].removeprefix("Bearer ")

    dados = jwt.decode(token, options={"verify_signature": False})

    assert set(dados) == {"nm_login", "host", "session_key", "iat", "exp"}
    assert dados["exp"] - dados["iat"] == 8 * 3600


@pytest.mark.parametrize("login", ["admin.demo", "nao.existe", "' OR '1'='1"])
def test_login_invalido_tem_sempre_a_mesma_resposta(api, login):
    resposta = api.post("/api/auth/login", json={"username": login, "password": "errada"})

    assert resposta.status_code == 401
    assert resposta.json() == {"status": "erro", "mensagem": "Usuário ou senha inválidos."}


def test_login_bloqueia_depois_de_cinco_erros_e_libera_com_o_tempo(api, relogio):
    def tentar(senha):
        return api.post("/api/auth/login", json={"username": "admin.demo", "password": senha})

    assert [tentar("errada").status_code for _ in range(5)] == [401] * 5
    bloqueado = tentar("demo1234")
    assert bloqueado.status_code == 429
    assert bloqueado.headers["Retry-After"] == "300"

    relogio.avancar(minutes=5, seconds=1)
    assert tentar("demo1234").status_code == 200


def test_sessao_expira_por_inatividade_mas_o_uso_a_mantem(api, entrar, relogio):
    cabecalho = entrar("admin.demo")
    for _ in range(3):
        relogio.avancar(minutes=29)
        assert api.get("/api/auth/me", headers=cabecalho).status_code == 200

    relogio.avancar(minutes=31)
    resposta = api.get("/api/auth/me", headers=cabecalho)

    assert resposta.status_code == 401
    assert "inatividade" in resposta.json()["mensagem"]


def test_token_vence_mesmo_com_a_sessao_em_uso(api, entrar, relogio):
    cabecalho = entrar("admin.demo")
    for _ in range(19):
        relogio.avancar(minutes=25)
        assert api.get("/api/auth/me", headers=cabecalho).status_code == 200

    relogio.avancar(minutes=10)

    assert api.get("/api/auth/me", headers=cabecalho).json()["mensagem"] == "Sessão expirada. Faça login novamente."


def test_novo_login_derruba_a_sessao_anterior(api, entrar):
    primeira, segunda = entrar("admin.demo"), entrar("admin.demo")

    assert api.get("/api/auth/me", headers=primeira).status_code == 401
    assert api.get("/api/auth/me", headers=segunda).status_code == 200


def test_logout_encerra_a_sessao(api, entrar):
    cabecalho = entrar("admin.demo")

    assert api.post("/api/auth/logout", headers=cabecalho).status_code == 200
    assert api.get("/api/auth/me", headers=cabecalho).status_code == 401


def test_token_assinado_com_outro_segredo_e_recusado(relogio):
    token = TokenService("x" * 40, 8, relogio).criar({"nm_login": "ADMIN.DEMO", "session_key": "s"})

    with pytest.raises(PortalException) as erro:
        TokenService(SEGREDO, 8, relogio).ler(token)

    assert erro.value.status_code == 401


def test_token_sem_assinatura_e_recusado(relogio):
    token = jwt.encode({"nm_login": "ADMIN.DEMO", "session_key": "s", "exp": 9_999_999_999}, None, algorithm="none")

    with pytest.raises(PortalException):
        TokenService(SEGREDO, 8, relogio).ler(token)


def test_token_service_exige_segredo():
    with pytest.raises(ConfiguracaoException):
        TokenService("", 8)


def test_hash_de_senha_usa_sal_e_nao_guarda_a_senha():
    protetor = ProtetorSenhaScrypt(custo=2**4)
    primeiro, segundo = protetor.gerar_hash("Senha#2026"), protetor.gerar_hash("Senha#2026")

    assert primeiro != segundo and "Senha#2026" not in primeiro
    assert protetor.conferir("Senha#2026", primeiro)
    assert not protetor.conferir("senha#2026", primeiro)
    assert not protetor.conferir("Senha#2026", "formato antigo")


def test_hash_antigo_continua_valido_se_o_custo_aumentar():
    antigo = ProtetorSenhaScrypt(custo=2**4).gerar_hash("Senha#2026")

    assert ProtetorSenhaScrypt(custo=2**5).conferir("Senha#2026", antigo)


def test_limitador_separa_as_chaves(relogio):
    from datetime import timedelta

    limitador = LimitadorMemoria(1, timedelta(minutes=5), relogio)
    limitador.registrar("a")

    limitador.verificar("b")
    with pytest.raises(MuitasTentativasException):
        limitador.verificar("a")
    limitador.limpar("a")
    limitador.verificar("a")


def test_usuario_troca_a_propria_senha(api, entrar):
    cabecalho = entrar("dados.demo")
    nova = {"nova_senha": "Outra#2026", "confirmacao_nova_senha": "Outra#2026"}

    assert api.post("/api/auth/change-password", headers=cabecalho, json=nova).status_code == 200

    entrar("dados.demo", "Outra#2026")
    antiga = api.post("/api/auth/login", json={"username": "dados.demo", "password": "demo1234"})
    assert antiga.status_code == 401


@pytest.mark.parametrize(
    ("senha", "confirmacao"),
    [("Ab#12", "Ab#12"), ("SemNumero#", "SemNumero#"), ("Semespecial12", "Semespecial12"), ("Nova#2026", "Nova#2027")],
)
def test_senha_fraca_ou_diferente_e_recusada(api, entrar, senha, confirmacao):
    corpo = {"nova_senha": senha, "confirmacao_nova_senha": confirmacao}

    assert api.post("/api/auth/change-password", headers=entrar("dados.demo"), json=corpo).status_code == 400


def test_troca_de_email_normaliza_valida_dominio_e_duplicidade(api, entrar):
    cabecalho = entrar("dados.demo")

    def trocar(email):
        return api.post("/api/auth/change-email", headers=cabecalho, json={"email": email})

    assert trocar(" Novo.Email@Example.com ").json()["email"] == "novo.email@example.com"
    assert trocar("alguem@outro-dominio.com").status_code == 400
    assert trocar("admin.demo@example.com").json()["mensagem"] == "Este e-mail já está vinculado a outro usuário."
    assert trocar("a@b@example.com").status_code == 400
