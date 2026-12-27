"""Escrita de PDF em Python puro: texto, linhas e retângulos em páginas A4.

Existe para o portal gerar a ata mesmo em um servidor sem navegador instalado.
"""

Cor = tuple[float, float, float]

LARGURA = 595.28
ALTURA = 841.89
MARGEM = 42.0
RODAPE = 58.0

LARANJA: Cor = (0.94, 0.22, 0.07)
AZUL: Cor = (0.04, 0.08, 0.15)
CINZA: Cor = (0.35, 0.43, 0.55)
BORDA: Cor = (0.82, 0.86, 0.90)
FUNDO_TABELA: Cor = (0.94, 0.96, 0.98)


class DocumentoPdf:
    def __init__(self, rodape: str) -> None:
        self.rodape = rodape
        self.paginas: list[list[bytes]] = []
        self.y = 0.0
        self.nova_pagina()

    @property
    def largura_util(self) -> float:
        return LARGURA - 2 * MARGEM

    def nova_pagina(self) -> None:
        self.paginas.append([])
        self.linha(MARGEM, 48, LARGURA - MARGEM, 48, BORDA, 0.5)
        self.texto(MARGEM, 30, self.rodape, 7, cor=CINZA)
        self.y = ALTURA - MARGEM

    def garantir_espaco(self, altura: float) -> None:
        if self.y - altura < RODAPE:
            self.nova_pagina()

    def texto(
        self, x: float, y: float, texto: str, tamanho: int, negrito: bool = False, cor: Cor = AZUL, espaco: float = 0
    ) -> None:
        fonte = "F2" if negrito else "F1"
        inicio = (
            f"BT {_cor(cor)} rg /{fonte} {tamanho} Tf {espaco:.2f} Tc 1 0 0 1 {x:.2f} {y:.2f} Tm ("
        ).encode("ascii")
        self.paginas[-1].append(inicio + _codificar(texto) + b") Tj ET")

    def linha(self, x1: float, y1: float, x2: float, y2: float, cor: Cor, espessura: float) -> None:
        self._comando(f"{_cor(cor)} RG {espessura:.2f} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def retangulo(self, x: float, y: float, largura: float, altura: float, cor: Cor) -> None:
        self._comando(f"{_cor(cor)} rg {x:.2f} {y:.2f} {largura:.2f} {altura:.2f} re f")

    def titulo_secao(self, titulo: str) -> None:
        self.garantir_espaco(52)
        self.texto(MARGEM, self.y, titulo.upper(), 8, negrito=True, cor=LARANJA, espaco=3)
        self.y -= 12
        self.linha(MARGEM, self.y, LARGURA - MARGEM, self.y, BORDA, 0.6)
        self.y -= 20

    def paragrafo(self, texto: str, tamanho: int = 10) -> None:
        for linha in quebrar_linhas(texto, self.largura_util, tamanho):
            self.garantir_espaco(28)
            self.texto(MARGEM, self.y, linha, tamanho)
            self.y -= tamanho + 6

    def linha_tabela(self, larguras: list[float], valores: list[str], cabecalho: bool = False) -> None:
        tamanho = 8
        celulas = [
            quebrar_linhas(valor or "-", largura - 16, tamanho)
            for valor, largura in zip(valores, larguras, strict=True)
        ]
        # Uma célula maior que a página continua na página seguinte.
        linhas_por_pagina = int((ALTURA - MARGEM - RODAPE - 40) / 12)
        total = max(len(celula) for celula in celulas)
        for inicio in range(0, total, linhas_por_pagina):
            self._bloco_tabela(
                larguras, [celula[inicio : inicio + linhas_por_pagina] for celula in celulas], tamanho, cabecalho
            )

    def _bloco_tabela(self, larguras: list[float], celulas: list[list[str]], tamanho: int, cabecalho: bool) -> None:
        altura = max(24, max(len(celula) for celula in celulas) * 12 + 14)
        self.garantir_espaco(altura + 8)
        base = self.y - altura + 4
        if cabecalho:
            self.retangulo(MARGEM, base, sum(larguras), altura, FUNDO_TABELA)
        for y in (self.y + 4, base):
            self.linha(MARGEM, y, MARGEM + sum(larguras), y, BORDA, 0.5)
        x = MARGEM
        for largura, celula in zip(larguras, celulas, strict=True):
            for indice, linha in enumerate(celula):
                self.texto(
                    x + 8, self.y - 10 - indice * 12, linha, tamanho, cabecalho, CINZA if cabecalho else AZUL
                )
            x += largura
        self.y -= altura

    def gerar(self) -> bytes:
        fonte = "<< /Type /Font /Subtype /Type1 /BaseFont /{} /Encoding /WinAnsiEncoding >>"
        objetos: list[bytes] = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"",
            fonte.format("Helvetica").encode("ascii"),
            fonte.format("Helvetica-Bold").encode("ascii"),
        ]
        paginas = []
        for comandos in self.paginas:
            id_pagina = len(objetos) + 1
            paginas.append(f"{id_pagina} 0 R")
            objetos.append(
                (
                    f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {LARGURA:.2f} {ALTURA:.2f}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {id_pagina + 1} 0 R >>"
                ).encode("ascii")
            )
            conteudo = b"\n".join(comandos)
            objetos.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(conteudo), conteudo))
        objetos[1] = f"<< /Type /Pages /Kids [{' '.join(paginas)}] /Count {len(paginas)} >>".encode("ascii")
        return _montar_arquivo(objetos)

    def _comando(self, comando: str) -> None:
        self.paginas[-1].append(comando.encode("ascii"))


def quebrar_linhas(texto: str, largura: float, tamanho: int) -> list[str]:
    maximo = max(12, int(largura / (tamanho * 0.52)))
    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        while len(palavra) > maximo:  # um link longo não pode sair da página
            if atual:
                linhas.append(atual)
                atual = ""
            linhas.append(palavra[:maximo])
            palavra = palavra[maximo:]
        candidato = f"{atual} {palavra}".strip()
        if len(candidato) <= maximo:
            atual = candidato
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas or ["-"]


def _cor(cor: Cor) -> str:
    return " ".join(f"{valor:.3f}" for valor in cor)


def _codificar(texto: str) -> bytes:
    # cp1252 é a codificação WinAnsi do PDF: cobre os acentos do português sem embutir fonte.
    bruto = texto.encode("cp1252", "replace")
    return bruto.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _montar_arquivo(objetos: list[bytes]) -> bytes:
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posicoes = []
    for indice, objeto in enumerate(objetos, start=1):
        posicoes.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (indice, objeto)
    inicio_xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for posicao in posicoes:
        pdf += b"%010d 00000 n \n" % posicao
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objetos) + 1, inicio_xref)
    return bytes(pdf)
