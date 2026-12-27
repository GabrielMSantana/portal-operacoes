from typing import Any

from src.infrastructure.pdf.documento import AZUL, CINZA, LARANJA, LARGURA, MARGEM, DocumentoPdf, quebrar_linhas
from src.shared.html_seguro import extrair_linhas
from src.shared.tempo import Relogio


class GeradorPdfPython:
    """Monta a ata pelos dados da visita, sem interpretar o HTML da tela."""

    def __init__(self, relogio: Relogio) -> None:
        self.relogio = relogio

    def gerar_ata(self, html: str, visita: dict[str, Any]) -> bytes:
        return _AtaPdf(visita, self._documento()).montar()

    def gerar_relatorio(self, html: str) -> bytes:
        documento = self._documento()
        documento.texto(MARGEM, documento.y, "Relatório de visitas", 18, negrito=True)
        documento.y -= 34
        for linha in extrair_linhas(html):
            documento.paragrafo(linha, 9)
        return documento.gerar()

    def _documento(self) -> DocumentoPdf:
        return DocumentoPdf(f"Documento gerado pelo Portal de Operações em {self.relogio():%d/%m/%Y às %H:%M}.")


class _AtaPdf:
    def __init__(self, visita: dict[str, Any], documento: DocumentoPdf) -> None:
        self.visita = visita
        self.pdf = documento

    def montar(self) -> bytes:
        self._cabecalho()
        self._identificacao()
        self._secao_texto("Pauta", "motivo_visita")
        self._participantes()
        self._secao_texto("Registro das discussões", "resumo_visita")
        self._secao_texto("Deliberações e decisões", "o_que_foi_feito")
        self._pendencias()
        self._secao_texto("Observações finais", "observacoes")
        return self.pdf.gerar()

    def _cabecalho(self) -> None:
        pdf = self.pdf
        pdf.retangulo(MARGEM, pdf.y - 5, 13, 6, LARANJA)
        pdf.texto(MARGEM + 22, pdf.y - 5, "PORTAL DE OPERAÇÕES", 7, negrito=True, espaco=3)
        pdf.texto(LARGURA - MARGEM - 60, pdf.y - 5, f"ATA-{self.visita['id']:05d}", 8, negrito=True)
        pdf.y -= 30
        pdf.texto(MARGEM, pdf.y, "ATA DE REUNIÃO", 18, negrito=True)
        pdf.y -= 16
        pdf.linha(MARGEM, pdf.y, LARGURA - MARGEM, pdf.y, AZUL, 1.0)
        pdf.y -= 30

    def _identificacao(self) -> None:
        self.pdf.titulo_secao("Identificação da reunião")
        ano, mes, dia = self.visita["date"].split("-")
        horario = f"{self.visita['horario_entrada'][:5]} - {self.visita['horario_saida'][:5]}"
        campos = [
            ("Cliente / Carteira", self.visita["carteira"]),
            ("Data", f"{dia}/{mes}/{ano}"),
            ("Horário", horario),
            ("Local / Formato", self.visita["local_visita"]),
            ("Responsável pelo registro", self.visita["nome_criacao"] or self.visita["login_criacao"]),
        ]
        preenchidos = [(rotulo, valor) for rotulo, valor in campos if valor]
        meia_largura = self.pdf.largura_util / 2 + 14
        for indice in range(0, len(preenchidos), 2):
            for coluna, (rotulo, valor) in enumerate(preenchidos[indice : indice + 2]):
                x = MARGEM + coluna * meia_largura
                self.pdf.texto(x, self.pdf.y, rotulo.upper(), 7, negrito=True, cor=CINZA, espaco=1.5)
                self.pdf.texto(x, self.pdf.y - 16, quebrar_linhas(valor, meia_largura - 28, 9)[0], 9, negrito=True)
            self.pdf.y -= 42

    def _secao_texto(self, titulo: str, campo: str) -> None:
        linhas = extrair_linhas(self.visita[campo] or "")
        if not linhas:
            return
        self.pdf.titulo_secao(titulo)
        for linha in linhas:
            self.pdf.paragrafo(linha)
        self.pdf.y -= 16

    def _participantes(self) -> None:
        if not self.visita["participantes"]:
            return
        self.pdf.titulo_secao("Participantes")
        largura = self.pdf.largura_util
        larguras = [largura * 0.16, largura * 0.30, largura * 0.24, largura * 0.30]
        self.pdf.linha_tabela(larguras, ["Tipo", "Nome", "Área / Cargo", "Observação"], cabecalho=True)
        for item in self.visita["participantes"]:
            self.pdf.linha_tabela(
                larguras, [item["tipo"].title(), item["nome"], item["area_cargo"], item["observacao"]]
            )
        self.pdf.y -= 26

    def _pendencias(self) -> None:
        if not self.visita["pendencias"]:
            return
        self.pdf.titulo_secao("Encaminhamentos e pendências")
        largura = self.pdf.largura_util
        larguras = [largura * 0.36, largura * 0.20, largura * 0.30, largura * 0.14]
        self.pdf.linha_tabela(larguras, ["Pendência", "Responsável", "Observação", "Situação"], cabecalho=True)
        for item in self.visita["pendencias"]:
            self.pdf.linha_tabela(
                larguras,
                [item["descricao"], item["responsavel"], item["observacao"], item["status_pendencia"].title()],
            )
        self.pdf.y -= 26
