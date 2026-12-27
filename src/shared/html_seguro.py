"""Sanitização de HTML sem dependência externa.

Há dois usos, com riscos diferentes:

- `limpar_texto_rico`: campos da agenda gravados no banco e exibidos para outras
  pessoas. Só passam tags de formatação, sem nenhum atributo.
- `limpar_documento`: HTML da ata e do relatório, que é aberto por um navegador
  *no servidor* para virar PDF. Sem limpeza, um `<iframe src="file:///...">` leria
  arquivos do servidor e um `<img src="http://...">` faria requisições de dentro da rede.
"""

import re
from html import escape
from html.parser import HTMLParser

TAGS_TEXTO_RICO = {"b", "br", "div", "em", "i", "li", "ol", "p", "strong", "u", "ul"}
EQUIVALENTES = {"b": "strong", "i": "em"}
TAGS_DOCUMENTO = TAGS_TEXTO_RICO | {
    "a", "article", "aside", "body", "caption", "col", "colgroup", "dd", "dl", "dt", "figcaption", "figure", "footer",
    "h1", "h2", "h3", "h4", "h5", "h6", "head", "header", "hr", "html", "img", "main", "section", "small", "span",
    "style", "sub", "sup", "table", "tbody", "td", "tfoot", "th", "thead", "time", "title", "tr", "wbr",
}  # fmt: skip
ATRIBUTOS_DOCUMENTO = {"alt", "class", "colspan", "dir", "height", "id", "lang", "rowspan", "src", "style", "title", "width"}
TAGS_SEM_FECHAMENTO = {"br", "col", "hr", "img", "wbr"}
# O conteúdo destas tags é descartado junto com elas.
TAGS_DESCARTADAS = {"script", "iframe", "object", "noscript", "template", "svg", "math", "textarea", "select"}
IMAGEM_EMBUTIDA = re.compile(r"data:image/(png|jpe?g|gif|webp);base64,[a-z0-9+/=\s]+", re.IGNORECASE)
# O CSS fecha url( sozinho no fim do texto, por isso o "$".
REFERENCIA_CSS = re.compile(r"""url\s*\(\s*("[^"]*"|'[^']*'|[^)]*)\s*(?:\)|$)""", re.IGNORECASE)
ESCAPE_CSS = re.compile(r"\\(?:([0-9a-f]{1,6})\s?|([g-z]))", re.IGNORECASE)
POLITICA_CONTEUDO = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src data:"


def limpar_css(css: str) -> str:
    """Remove o que faz o CSS buscar recursos ou executar código."""
    limpo = _limpar_css_uma_vez(css)
    # Tirar um trecho pode juntar os vizinhos em outro proibido (@imp@import;ort), por isso repete até estabilizar.
    while limpo != css:
        css, limpo = limpo, _limpar_css_uma_vez(limpo)
    return limpo


def _limpar_css_uma_vez(css: str) -> str:
    sem_comentarios = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    # Escapes (\75rl, u\rl) esconderiam url( e @import dos filtros abaixo.
    legivel = ESCAPE_CSS.sub(_ler_escape, sem_comentarios)
    sem_import = re.sub(r"@import[^;]*;?", "", legivel, flags=re.IGNORECASE)
    sem_url = REFERENCIA_CSS.sub(_manter_so_embutida, sem_import)
    return re.sub(r"image-set\s*\(|expression\s*\(|javascript:|</", "", sem_url, flags=re.IGNORECASE)


def _ler_escape(escape_css: re.Match[str]) -> str:
    """Traduz só letras, números e os sinais que montam um endereço; `content: "\\2022"` continua como está."""
    if escape_css.group(2):
        return escape_css.group(2)
    codigo = int(escape_css.group(1), 16)
    caractere = chr(codigo) if 0 < codigo < 128 else ""
    return caractere if caractere.isalnum() or caractere in set("@(:/") else escape_css.group(0)


def _manter_so_embutida(referencia: re.Match[str]) -> str:
    destino = referencia.group(1).strip().strip("'\"").strip()
    return referencia.group(0) if destino.lower().startswith(("data:image/", "data:font/")) else "none"


class _Limpador(HTMLParser):
    def __init__(self, tags: set[str], atributos: set[str]) -> None:
        super().__init__(convert_charrefs=True)
        self.tags = tags
        self.atributos = atributos
        self.saida: list[str] = []
        self.descartando: list[str] = []
        self.em_style = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in TAGS_DESCARTADAS:
            self.descartando.append(tag)
            return
        if self.descartando or tag not in self.tags:
            return
        nome = EQUIVALENTES.get(tag, tag) if self.tags is TAGS_TEXTO_RICO else tag
        self.saida.append(f"<{nome}{self._atributos(attrs)}>")
        self.em_style = nome == "style"

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in TAGS_DESCARTADAS:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.descartando:
            if tag == self.descartando[-1]:
                self.descartando.pop()
            return
        if tag not in self.tags or tag in TAGS_SEM_FECHAMENTO:
            return
        nome = EQUIVALENTES.get(tag, tag) if self.tags is TAGS_TEXTO_RICO else tag
        self.saida.append(f"</{nome}>")
        self.em_style = False

    def handle_data(self, data: str) -> None:
        if not self.descartando:
            self.saida.append(limpar_css(data) if self.em_style else escape(data, quote=False))

    def _atributos(self, attrs: list[tuple[str, str | None]]) -> str:
        partes = []
        for nome, valor in attrs:
            permitido = nome in self.atributos or (self.atributos and re.fullmatch(r"data-[a-z-]+", nome))
            if not permitido:
                continue
            texto = valor or ""
            if nome == "src" and not IMAGEM_EMBUTIDA.fullmatch(texto.strip()):
                continue
            if nome == "style":
                texto = limpar_css(texto)
            partes.append(f' {nome}="{escape(texto)}"')
        return "".join(partes)


def _limpar(html: str, tags: set[str], atributos: set[str]) -> str:
    limpador = _Limpador(tags, atributos)
    limpador.feed(html)
    limpador.close()
    return "".join(limpador.saida)


def limpar_texto_rico(valor: str) -> str:
    return _limpar(valor, TAGS_TEXTO_RICO, set()).strip()


def limpar_documento(html: str) -> str:
    conteudo = _limpar(html, TAGS_DOCUMENTO, ATRIBUTOS_DOCUMENTO)
    # Segunda barreira: mesmo que algo escape da limpeza, a política bloqueia script e rede.
    cabecalho = f'<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{POLITICA_CONTEUDO}">'
    if "<head>" in conteudo:
        return "<!doctype html>" + conteudo.replace("<head>", f"<head>{cabecalho}", 1)
    return f"<!doctype html><html><head>{cabecalho}</head><body>{conteudo}</body></html>"


class _ExtratorTexto(HTMLParser):
    QUEBRAS = {"br", "div", "h1", "h2", "h3", "h4", "h5", "h6", "header", "li", "p", "section", "table", "tr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self.ignorando = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"style", "title"} | TAGS_DESCARTADAS:
            self.ignorando += 1
        elif tag in self.QUEBRAS:
            self.partes.append("\n")
        elif tag in {"td", "th"}:
            self.partes.append("  ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"style", "title"} | TAGS_DESCARTADAS:
            self.ignorando = max(0, self.ignorando - 1)

    def handle_data(self, data: str) -> None:
        if not self.ignorando:
            self.partes.append(re.sub(r"\s+", " ", data))


def extrair_linhas(html: str) -> list[str]:
    """Texto puro do HTML, uma linha por bloco. Usado no PDF sem navegador."""
    extrator = _ExtratorTexto()
    extrator.feed(html)
    extrator.close()
    return [" ".join(linha.split()) for linha in "".join(extrator.partes).split("\n") if linha.strip()]
