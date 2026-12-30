import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.infrastructure.pdf import navegador
from src.infrastructure.pdf.documento import DocumentoPdf, quebrar_linhas
from src.infrastructure.pdf.navegador import GeradorPdfNavegador, montar_gerador_pdf
from src.infrastructure.pdf.python_puro import GeradorPdfPython
from src.shared.exception import ConfiguracaoException


def _visita(ambiente, **campos):
    return {**ambiente.container.agenda.listar()[-1], **campos}


def _textos(pdf):
    return [
        trecho.replace(b"\\(", b"(").replace(b"\\)", b")").replace(b"\\\\", b"\\").decode("cp1252")
        for trecho in re.findall(rb"Tm \((.*?)\) Tj ET", pdf)
    ]


def _conferir_estrutura(pdf):
    """As posições da tabela xref precisam apontar para cada objeto, senão o leitor recusa o arquivo."""
    inicio = int(re.search(rb"startxref\n(\d+)\n%%EOF$", pdf)[1])
    posicoes = [int(posicao) for posicao in re.findall(rb"(\d{10}) 00000 n ", pdf[inicio:])]
    for numero, posicao in enumerate(posicoes, start=1):
        assert pdf[posicao:].startswith(b"%d 0 obj\n" % numero)


def test_ata_traz_os_dados_da_visita_com_acentos(ambiente, relogio):
    visita = _visita(ambiente, carteira="Alfa (Região \\ Sul)", resumo_visita="<p>Tom &amp; Ana</p>")

    pdf = GeradorPdfPython(relogio).gerar_ata("<p>ignorado</p>", visita)

    textos = _textos(pdf)
    _conferir_estrutura(pdf)
    for esperado in (
        "ATA DE REUNIÃO",
        "Alfa (Região \\ Sul)",
        "31/12/2025",
        "Tom & Ana",
        "Clara Cliente",
        "Pendente",
        "Documento gerado pelo Portal de Operações em 15/01/2026 às 09:00.",
    ):
        assert esperado in textos


def test_texto_longo_ocupa_mais_paginas(ambiente, relogio):
    visita = _visita(ambiente, resumo_visita="palavra " * 3000)
    visita["pendencias"][0]["descricao"] = "tarefa " * 600

    pdf = GeradorPdfPython(relogio).gerar_ata("", visita)

    paginas = int(re.search(rb"/Count (\d+)", pdf)[1])
    _conferir_estrutura(pdf)
    assert paginas > 3
    assert sum("Documento gerado" in texto for texto in _textos(pdf)) == paginas
    alturas = [float(y) for y in re.findall(rb"1 0 0 1 [\d.]+ ([-\d.]+) Tm", pdf)]
    assert min(alturas) == 30  # nada passa do rodapé


def test_relatorio_usa_o_texto_do_html(relogio):
    pdf = GeradorPdfPython(relogio).gerar_relatorio("<h1>Visitas</h1><p>Carteira Alfa</p>")

    assert {"Relatório de visitas", "Visitas", "Carteira Alfa"} <= set(_textos(pdf))


def test_palavra_maior_que_a_linha_e_quebrada():
    linhas = quebrar_linhas("a " + "x" * 200, 100, 10)

    assert max(map(len, linhas)) <= 19
    assert "".join(linhas).count("x") == 200


def test_documento_vazio_e_valido():
    _conferir_estrutura(DocumentoPdf("rodapé").gerar())


@pytest.fixture
def executavel(tmp_path):
    caminho = tmp_path / "chrome.exe"
    caminho.touch()
    return caminho


def test_navegador_roda_isolado(executavel, relogio, monkeypatch):
    chamadas = []

    def executar(comando, **opcoes):
        chamadas.append((comando, opcoes))
        saida = next(item for item in comando if item.startswith("--print-to-pdf=")).partition("=")[2]
        Path(saida).write_bytes(b"%PDF-1.4")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", executar)

    assert GeradorPdfNavegador(executavel, GeradorPdfPython(relogio)).gerar_relatorio("<p>x</p>") == b"%PDF-1.4"
    comando, opcoes = chamadas[0]
    assert "--no-sandbox" not in comando
    assert "--host-resolver-rules=MAP * ~NOTFOUND" in comando
    assert opcoes["timeout"] == 90


@pytest.mark.parametrize("falha", ["sem arquivo", "tempo"])
def test_se_o_navegador_falhar_o_pdf_sai_em_python(executavel, relogio, monkeypatch, falha):
    def executar(comando, **opcoes):
        if falha == "tempo":
            raise subprocess.TimeoutExpired(comando, 90)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", executar)

    pdf = GeradorPdfNavegador(executavel, GeradorPdfPython(relogio)).gerar_relatorio("<p>Carteira Alfa</p>")

    assert "Carteira Alfa" in _textos(pdf)


def test_escolha_do_gerador(executavel, relogio, monkeypatch):
    monkeypatch.setattr(navegador, "_procurar_navegador", lambda: executavel)
    assert isinstance(montar_gerador_pdf("auto", relogio), GeradorPdfNavegador)
    assert isinstance(montar_gerador_pdf("nunca", relogio), GeradorPdfPython)
    assert isinstance(montar_gerador_pdf(str(executavel), relogio), GeradorPdfNavegador)

    monkeypatch.setattr(navegador, "_procurar_navegador", lambda: None)
    assert isinstance(montar_gerador_pdf("auto", relogio), GeradorPdfPython)
    with pytest.raises(ConfiguracaoException):
        montar_gerador_pdf("C:/nao/existe.exe", relogio)
