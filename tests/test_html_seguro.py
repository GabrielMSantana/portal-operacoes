import pytest

from src.shared.html_seguro import extrair_linhas, limpar_css, limpar_documento, limpar_texto_rico


@pytest.mark.parametrize(
    ("entrada", "saida"),
    [
        ("texto simples", "texto simples"),
        ("5 < 10 & 3 > 1", "5 &lt; 10 &amp; 3 &gt; 1"),
        ("<b>a</b><i>b</i><u>c</u>", "<strong>a</strong><em>b</em><u>c</u>"),
        ("<ul><li>um</li></ul>", "<ul><li>um</li></ul>"),
        ('<div style="x" onclick="y">a</div>', "<div>a</div>"),
        ("<script>alert(1)</script>ok", "ok"),
        ("<svg><script>x</script></svg>ok", "ok"),
        ("<scr<script>ipt>alert(1)</script>", "ipt&gt;alert(1)"),
        ("&lt;script&gt;", "&lt;script&gt;"),
        ('<a href="javascript:x">link</a>', "link"),
        ("a<br>b", "a<br>b"),
    ],
)
def test_texto_rico(entrada, saida):
    assert limpar_texto_rico(entrada) == saida


def test_limpar_duas_vezes_nao_muda_o_resultado():
    uma_vez = limpar_texto_rico("<p>Tom &amp; Ana < 3</p>")

    assert limpar_texto_rico(uma_vez) == uma_vez


@pytest.mark.parametrize(
    "perigo",
    [
        "<script>x</script>",
        '<iframe src="file:///c:/windows/win.ini"></iframe>',
        '<img src="http://169.254.169.254/x">',
        '<img src="file:///etc/passwd">',
        '<img src="data:text/html;base64,PHNjcmlwdD4=">',
        '<embed src="http://interno/x">',
        '<object data="http://interno/x"></object>',
        '<link rel="stylesheet" href="http://interno/x">',
        '<base href="http://interno/">',
        '<form action="http://interno/"><input name="a"></form>',
        '<meta http-equiv="refresh" content="0;url=http://interno/">',
        '<p style="background:url(http://interno/x)">a</p>',
        "<style>@import 'http://interno/x'; p{background:url(\"http://interno/x\")}</style>",
        r"<style>p{background:\75rl(http://interno/x)}</style>",
        r"<style>p{background:u\rl(http://interno/x)}</style>",
        r"<style>\40import 'http://interno/x';</style>",
        "<style>@imp@import;ort 'http://interno/x';</style>",
        "<style>p{background:u/**/rl(http://interno/x)}</style>",
        "<style>p{background:url(http://interno/x</style>",
        '<body onload="x()">a</body>',
    ],
)
def test_documento_do_pdf_perde_script_rede_e_arquivos_locais(perigo):
    limpo = limpar_documento(perigo).split("</head>", 1)
    corpo = " ".join(limpo).split('font-src data:">', 1)[1].lower()

    for proibido in ("http://", "file:", "script", "iframe", "<embed", "<object", "<link", "<base", "<form", "onload", "refresh"):
        assert proibido not in corpo


def test_documento_mantem_a_aparencia_e_ganha_politica_de_conteudo():
    html = (
        "<html><head><style>p{color:#111}</style></head><body>"
        '<p class="a" style="color:red">Olá</p><img src="data:image/png;base64,iVBORw0KGgo="></body></html>'
    )

    limpo = limpar_documento(html)

    assert "default-src 'none'" in limpo
    for trecho in ("p{color:#111}", '<p class="a" style="color:red">Olá</p>', "data:image/png;base64,iVBORw0KGgo="):
        assert trecho in limpo


@pytest.mark.parametrize(
    "css",
    ["p{background:url(data:image/png;base64,AAAA)}", r".md\:flex{display:flex}", r'li::before{content:"\2022"}'],
)
def test_css_legitimo_nao_muda(css):
    assert limpar_css(css) == css


def test_extrair_linhas():
    html = "<style>p{}</style><h1>Título</h1><p>Linha   um</p><table><tr><td>a</td><td>b &amp; c</td></tr></table>"

    assert extrair_linhas(html) == ["Título", "Linha um", "a b & c"]
