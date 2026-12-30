import re
from email import message_from_bytes, policy

import pytest

CPF = "00000000004"
NOVA = {"nova_senha": "Nova#2026", "confirmacao_nova_senha": "Nova#2026"}


@pytest.fixture
def ler_token(ambiente):
    def _ler():
        caminho = max(ambiente.pasta_emails.glob("*.eml"))
        mensagem = message_from_bytes(caminho.read_bytes(), policy=policy.default)
        assert mensagem["To"] == "atendente.demo@example.com"
        return re.search(r">(\d{6})<", mensagem.get_body(("html",)).get_content())[1]

    return _ler


def pedir(api, cpf=CPF):
    return api.post("/api/auth/password-reset", json={"cpf": cpf})


def confirmar(api, token, cpf=CPF):
    return api.post("/api/auth/password-reset/confirm", json={"cpf": cpf, "token": token, **NOVA})


@pytest.mark.parametrize("rota", ["/api/auth/password-reset", "/api/auth/password-reset/lookup"])
def test_resposta_nao_revela_se_o_cpf_existe(api, rota):
    existe = api.post(rota, json={"cpf": "000.000.000-04"})
    nao_existe = api.post(rota, json={"cpf": "99999999999"})

    assert existe.status_code == nao_existe.status_code == 200
    assert existe.json() == nao_existe.json()
    assert "atendente" not in existe.text.lower()


def test_cpf_desconhecido_nao_gera_email(api, ambiente):
    pedir(api, "99999999999")

    assert not list(ambiente.pasta_emails.glob("*"))


def test_token_troca_a_senha_uma_vez_e_derruba_as_sessoes(api, entrar, ler_token):
    sessao = entrar("atendente.demo")
    pedir(api)
    token = ler_token()

    assert confirmar(api, token).status_code == 200

    assert api.get("/api/auth/me", headers=sessao).status_code == 401
    entrar("atendente.demo", "Nova#2026")
    assert confirmar(api, token).status_code == 400


def test_token_vence_em_quinze_minutos(api, relogio, ler_token):
    pedir(api)
    token = ler_token()
    relogio.avancar(minutes=15, seconds=1)

    assert confirmar(api, token).status_code == 400


def test_token_certo_nao_vale_depois_de_cinco_erros(api, ler_token):
    pedir(api)
    token = ler_token()
    errado = "000000" if token != "000000" else "111111"

    assert {confirmar(api, errado).status_code for _ in range(5)} == {400}

    assert confirmar(api, token).status_code == 400


def test_token_de_uma_pessoa_nao_serve_para_outra(api, ler_token):
    pedir(api)
    token = ler_token()

    assert confirmar(api, token, cpf="00000000001").status_code == 400


def test_banco_guarda_so_o_hash_do_token(api, ambiente, ler_token):
    pedir(api)

    linha = ambiente.banco.buscar_um("SELECT HASH_TOKEN AS h FROM portal_TB_RECUPERACAO_SENHA")

    assert ler_token() not in linha["h"]
    assert len(linha["h"]) == 64


def test_pedidos_em_excesso_sao_bloqueados(api):
    respostas = [pedir(api).status_code for _ in range(6)]

    assert respostas == [200] * 5 + [429]
