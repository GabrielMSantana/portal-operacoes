import logging
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from src.application.ports.mensageria import GeradorPdf
from src.infrastructure.pdf.python_puro import GeradorPdfPython
from src.shared.exception import ConfiguracaoException
from src.shared.tempo import Relogio

logger = logging.getLogger("portal.pdf")

EXECUTAVEIS = ("chrome", "msedge", "google-chrome", "chromium", "chromium-browser")
CAMINHOS_WINDOWS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)


class GeradorPdfNavegador:
    """Imprime o HTML da tela com Chrome ou Edge sem janela, para o PDF sair igual ao que o usuário viu.

    O HTML vem do cliente: chega sanitizado e com uma política de conteúdo que bloqueia script e rede.
    O navegador ainda roda sem resolver nomes e com a sandbox ligada.
    Se ele falhar, a ata sai pelo gerador em Python em vez de virar erro para o usuário.
    """

    TIMEOUT_SEGUNDOS = 90

    def __init__(self, executavel: Path, reserva: GeradorPdf) -> None:
        self.executavel = executavel
        self.reserva = reserva

    def gerar_ata(self, html: str, visita: dict[str, Any]) -> bytes:
        return self._imprimir(html) or self.reserva.gerar_ata(html, visita)

    def gerar_relatorio(self, html: str) -> bytes:
        return self._imprimir(html) or self.reserva.gerar_relatorio(html)

    def montar_comando(self, pasta: Path) -> list[str]:
        return [
            str(self.executavel),
            "--headless=new",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--host-resolver-rules=MAP * ~NOTFOUND",
            "--no-first-run",
            f"--user-data-dir={pasta / 'perfil'}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pasta / 'saida.pdf'}",
            (pasta / "entrada.html").as_uri(),
        ]

    def _imprimir(self, html: str) -> bytes | None:
        with TemporaryDirectory(prefix="portal-pdf-", ignore_cleanup_errors=True) as temporaria:
            pasta = Path(temporaria)
            (pasta / "entrada.html").write_text(html, encoding="utf-8")
            try:
                resultado = subprocess.run(
                    self.montar_comando(pasta), check=False, capture_output=True, timeout=self.TIMEOUT_SEGUNDOS
                )
            except (OSError, subprocess.TimeoutExpired):
                logger.exception("Navegador não respondeu. O PDF será gerado em Python.")
                return None
            saida = pasta / "saida.pdf"
            if not saida.exists():
                logger.error("Navegador não gerou o PDF (código %s). Usando o gerador em Python.", resultado.returncode)
                return None
            return saida.read_bytes()


def montar_gerador_pdf(opcao: str, relogio: Relogio) -> GeradorPdf:
    """`auto` usa o navegador se houver um; `nunca` usa sempre o gerador em Python; ou o caminho do executável."""
    em_python = GeradorPdfPython(relogio)
    if opcao.lower() == "nunca":
        return em_python
    if opcao.lower() == "auto":
        encontrado = _procurar_navegador()
        return GeradorPdfNavegador(encontrado, em_python) if encontrado else em_python
    if not Path(opcao).is_file():
        raise ConfiguracaoException("PDF_NAVEGADOR não aponta para um executável existente.")
    return GeradorPdfNavegador(Path(opcao), em_python)


def _procurar_navegador() -> Path | None:
    candidatos = [*(shutil.which(nome) for nome in EXECUTAVEIS), *CAMINHOS_WINDOWS]
    return next((Path(caminho) for caminho in candidatos if caminho and Path(caminho).is_file()), None)
