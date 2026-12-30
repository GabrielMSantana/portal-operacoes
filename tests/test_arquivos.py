import os
import subprocess
from datetime import datetime
from types import SimpleNamespace

import pytest

from src.config.settings import ConfigArquivos
from src.infrastructure.fileshare.caminhos import ResolvedorCaminhos
from src.infrastructure.fileshare.cliente import ClienteCompartilhamento, Entrada
from src.infrastructure.fileshare.smb import SistemaArquivosSmb
from src.shared.exception import ConfiguracaoException, IntegracaoException, NaoEncontradoException, PortalException

RAIZ = "//servidor-demo/compartilhado"


@pytest.fixture
def dados(entrar):
    return entrar("dados.demo")


@pytest.fixture
def enviar(api, dados):
    def _enviar(*arquivos, pasta=f"{RAIZ}/Entrada"):
        return api.post(
            "/api/arquivos/upload",
            headers=dados,
            data={"pasta_destino": pasta},
            files=[("arquivos", arquivo) for arquivo in arquivos],
        )

    return _enviar


@pytest.fixture
def baixar(api, dados):
    def _baixar(caminho):
        return api.get("/api/arquivos/download", headers=dados, params={"caminho_arquivo": caminho})

    return _baixar


def _auditoria(ambiente):
    return ambiente.banco.buscar_todos("SELECT * FROM portal_TB_LOG_ARQUIVO ORDER BY ID")


def test_navegacao_comeca_no_servidor_e_lista_pastas_primeiro(api, dados):
    def navegar(caminho):
        return api.get("/api/arquivos/navegar", headers=dados, params={"caminho": caminho}).json()

    assert [item["caminho"] for item in navegar("//servidor-demo")["itens"]] == [RAIZ]
    relatorios = navegar("\\\\servidor-demo\\compartilhado\\Relatorios\\")
    assert relatorios["caminho_atual"] == f"{RAIZ}/Relatorios"
    assert [(item["tipo"], item["nome"]) for item in relatorios["itens"]] == [("pasta", "2026"), ("arquivo", "leia-me.txt")]


def test_listagem_percorre_as_subpastas(api, dados):
    corpo = api.get("/api/arquivos", headers=dados, params={"caminho": f"{RAIZ}/Relatorios"}).json()

    assert corpo["quantidade"] == 3
    assert corpo["arquivos"][0] == {
        "nome": "leia-me",
        "extensao": ".txt",
        "pasta": "Relatorios",
        "caminho_arquivo": "Relatorios/leia-me.txt",
        "data_modificacao": "13/01/2026 07:00",
        "tamanho_bytes": 51,
    }


def test_upload_e_download_ficam_na_auditoria(enviar, baixar, ambiente):
    assert enviar(("C:\\fakepath\\carga.csv", b"id;1")).status_code == 201

    resposta = baixar(f"{RAIZ}/Entrada/carga.csv")

    assert resposta.content == b"id;1"
    assert resposta.headers["Content-Disposition"] == "attachment; filename*=UTF-8''carga.csv"
    upload, download = _auditoria(ambiente)
    assert (upload["TP_OPERACAO"], download["TP_OPERACAO"]) == ("UPLOAD", "DOWNLOAD")
    assert {
        campo: upload[campo]
        for campo in ("NM_LOGIN", "NM_SERVIDOR", "NM_COMPARTILHAMENTO", "CAMINHO_RELATIVO", "TAMANHO_BYTES", "DT_OPERACAO")
    } == {
        "NM_LOGIN": "DADOS.DEMO",
        "NM_SERVIDOR": "servidor-demo",
        "NM_COMPARTILHAMENTO": "compartilhado",
        "CAMINHO_RELATIVO": "Entrada/carga.csv",
        "TAMANHO_BYTES": 4,
        "DT_OPERACAO": "2026-01-15 09:00:00",
    }


def test_falha_na_auditoria_nao_impede_o_download(baixar, ambiente, caplog):
    ambiente.banco.executar("DROP TABLE portal_TB_LOG_ARQUIVO")

    assert baixar(f"{RAIZ}/Relatorios/leia-me.txt").status_code == 200
    assert "Falha ao registrar auditoria" in caplog.text


@pytest.mark.parametrize(
    "caminho",
    [
        f"{RAIZ}/../../portal.db",
        f"{RAIZ}/Relatorios/..\\..\\..\\portal.db",
        f"{RAIZ}/leia-me.txt:fluxo",
        f"{RAIZ}/NUL",
        f"{RAIZ}/com1.txt",
        f"{RAIZ}/arquivo.txt.",
        "//servidor-demo/c$/Windows/win.ini",
        "//servidor-demo/compartilhado-vizinho/x.txt",
        "//outro-servidor/compartilhado/x.txt",
        "C:/Windows/win.ini",
        "/etc/passwd",
        "Relatorios/leia-me.txt",
        "",
    ],
)
def test_caminho_fora_da_raiz_e_recusado(baixar, ambiente, caminho):
    assert baixar(caminho).status_code == 400
    assert _auditoria(ambiente) == []


def test_link_dentro_da_raiz_nao_leva_para_fora(baixar, api, dados, ambiente, tmp_path):
    segredo = tmp_path / "segredo"
    segredo.mkdir()
    (segredo / "senha.txt").write_text("x")
    link = ambiente.pasta_arquivos / "servidor-demo" / "compartilhado" / "atalho"
    if os.name == "nt":  # junção não exige privilégio de administrador
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(segredo)], check=True, capture_output=True)
    else:
        link.symlink_to(segredo, target_is_directory=True)

    assert baixar(f"{RAIZ}/atalho/senha.txt").status_code == 404
    listagem = api.get("/api/arquivos", headers=dados, params={"caminho": RAIZ}).json()
    assert "senha" not in {arquivo["nome"] for arquivo in listagem["arquivos"]}


@pytest.mark.parametrize("nome", ["programa.exe", "macro.VBS", "pagina.html", "imagem.svg"])
def test_tipo_perigoso_e_recusado_no_upload(enviar, ambiente, nome):
    assert enviar(("ok.csv", b"1"), (nome, b"x")).status_code == 415
    assert _auditoria(ambiente) == []


def test_extensao_perigosa_no_destino_tambem_e_recusada(enviar):
    assert enviar(("ok.csv", b"x"), pasta=f"{RAIZ}/Entrada/programa.exe").status_code == 415


def test_destino_pode_ser_o_nome_final_de_um_arquivo_so(enviar, baixar):
    destino = f"{RAIZ}/Nova/renomeado.csv"

    assert enviar(("a.csv", b"1"), ("b.csv", b"2"), pasta=destino).status_code == 400
    assert enviar(("a.csv", b"1"), pasta=destino).json()["arquivos"][0]["caminho_arquivo"] == "Nova/renomeado.csv"
    assert baixar(destino).content == b"1"


def test_pasta_existente_com_ponto_no_nome_continua_sendo_pasta(enviar, ambiente):
    (ambiente.pasta_arquivos / "servidor-demo" / "compartilhado" / "v1.2").mkdir()

    corpo = enviar(("a.csv", b"1"), ("b.csv", b"2"), pasta=f"{RAIZ}/v1.2").json()

    assert [arquivo["caminho_arquivo"] for arquivo in corpo["arquivos"]] == ["v1.2/a.csv", "v1.2/b.csv"]


def test_nomes_repetidos_no_mesmo_envio_sao_recusados(enviar):
    assert enviar(("a.csv", b"1"), ("A.csv", b"2")).status_code == 400


def test_inexistente_e_pasta_no_download(baixar):
    assert baixar(f"{RAIZ}/nao-existe.txt").status_code == 404
    assert baixar(f"{RAIZ}/Relatorios").status_code == 400


def test_raiz_mais_especifica_vence_e_a_configuracao_e_validada():
    caminhos = ResolvedorCaminhos(("//srv/dados", "\\\\srv\\dados\\privado"))

    assert caminhos.resolver("//SRV/Dados/Privado/x").caminho == "//srv/dados/privado/x"
    for raizes in ((), ("//srv",)):
        with pytest.raises(ConfiguracaoException):
            ResolvedorCaminhos(raizes)


class SmbFalso:
    """Substitui o módulo smbclient e anota as chamadas."""

    def __init__(self, links=(), erro_sessao=None):
        self.sessoes, self.gravados, self.pastas = [], {}, []
        self.erro_sessao = erro_sessao
        self.path = SimpleNamespace(islink=lambda caminho: caminho in links, isdir=lambda caminho: "." not in caminho)

    def register_session(self, servidor, username, password):
        if self.erro_sessao:
            raise self.erro_sessao
        self.sessoes.append((servidor, username, password))

    def stat(self, caminho):
        if caminho not in self.gravados:
            raise FileNotFoundError(caminho)
        return SimpleNamespace(st_mtime=0, st_size=len(self.gravados[caminho]))

    def makedirs(self, caminho, exist_ok):
        self.pastas.append(caminho)

    def open_file(self, caminho, mode):
        return ArquivoFalso(self.gravados, caminho)


class ArquivoFalso:
    def __init__(self, gravados, caminho):
        self.gravados, self.caminho = gravados, caminho

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def write(self, conteudo):
        self.gravados[self.caminho] = conteudo

    def read(self):
        return self.gravados[self.caminho]


def _cliente_smb(falso, monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "smbclient", falso)
    config = ConfigArquivos(raizes=("//srv/dados",), usuario="robo", senha="x")
    return ClienteCompartilhamento(ResolvedorCaminhos(config.raizes), SistemaArquivosSmb(config))


def test_smb_monta_caminho_unc_e_usa_as_credenciais(monkeypatch):
    falso = SmbFalso()
    cliente = _cliente_smb(falso, monkeypatch)

    cliente.salvar("//srv/dados/Entrada/a.csv", b"1")

    assert falso.gravados == {r"\\srv\dados\Entrada\a.csv": b"1"}
    assert falso.pastas == [r"\\srv\dados\Entrada"]
    assert set(falso.sessoes) == {("srv", "robo", "x")}
    assert cliente.ler("//srv/dados/Entrada/a.csv") == ("//srv/dados/Entrada/a.csv", b"1")


def test_smb_recusa_link_e_esconde_o_erro_de_conexao(monkeypatch):
    com_link = _cliente_smb(SmbFalso(links={r"\\srv\dados\atalho"}), monkeypatch)
    with pytest.raises(NaoEncontradoException):
        com_link.ler("//srv/dados/atalho/x.csv")

    fora_do_ar = _cliente_smb(SmbFalso(erro_sessao=OSError("senha errada")), monkeypatch)
    with pytest.raises(IntegracaoException) as erro:
        fora_do_ar.ler("//srv/dados/x.csv")
    assert "senha" not in erro.value.message


def test_disco_inteiro_esconde_pastas_de_sistema():
    itens = [
        Entrada(nome, True, datetime(2026, 1, 1), 0, oculto)
        for nome, oculto in (("Windows", False), ("$Recycle.Bin", False), ("Dados", False), ("Interna", True))
    ]
    sistema = SimpleNamespace(consultar=lambda destino: itens[2], listar=lambda destino: itens)

    _, disco = ClienteCompartilhamento(ResolvedorCaminhos(("//srv/d",)), sistema).navegar("//srv/d/")
    _, pasta = ClienteCompartilhamento(ResolvedorCaminhos(("//srv/dados",)), sistema).navegar("//srv/dados/")

    assert [item.nome for item in disco] == ["Dados"]
    assert len(pasta) == 4


def test_falha_no_meio_do_envio_audita_o_que_foi_gravado(ambiente, monkeypatch):
    from src.domain.entities.arquivo_recebido import ArquivoRecebido

    servico = ambiente.container.arquivos
    salvar = servico.client.salvar

    def falhar_no_segundo(caminho, conteudo):
        if caminho.endswith("b.csv"):
            raise PortalException("disco cheio")
        return salvar(caminho, conteudo)

    monkeypatch.setattr(servico.client, "salvar", falhar_no_segundo)
    _, usuario = ambiente.container.auth.login("dados.demo", "demo1234", "teste")
    envio = [ArquivoRecebido("a.csv", b"1"), ArquivoRecebido("b.csv", b"2")]

    with pytest.raises(PortalException):
        servico.carregar_arquivos(envio, RAIZ, usuario, "teste")

    assert [evento["NM_ARQUIVO"] for evento in _auditoria(ambiente)] == ["a.csv"]
