"""Linha de comando do Portal de Operações.

python main.py demo               prepara dados sintéticos e sobe a API em http://localhost:8000
python main.py demo --verificar   percorre um fluxo completo sem subir servidor (usado no CI)
python main.py servir             sobe a API de produção, configurada pelo .env
python main.py sincronizar        atualiza os usuários pelo diretório corporativo uma vez
"""

import argparse
import os
import shutil
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

from src.config import settings
from src.infrastructure.logger.logger_config import configurar_logs
from src.shared.exception import ConfiguracaoException, PortalException

RAIZ = Path(__file__).resolve().parent
PASTA_DEMO = RAIZ / "demo_saida"


def main() -> int:
    parser = argparse.ArgumentParser(description="Portal de Operações")
    comandos = parser.add_subparsers(dest="comando", required=True)
    demo = comandos.add_parser("demo", help="roda com dados sintéticos, sem banco nem rede")
    demo.add_argument("--verificar", action="store_true", help="confere o fluxo completo e sai")
    comandos.add_parser("servir", help="sobe a API de produção")
    comandos.add_parser("sincronizar", help="sincroniza os usuários com o diretório")
    argumentos = parser.parse_args()

    # O console do Windows nem sempre usa UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(RAIZ)
    settings.carregar_env()
    if argumentos.comando == "demo" and argumentos.verificar:
        return verificar_demo()
    modo_demo = os.getenv("PORTAL_MODO", "").strip().lower() == "demo"
    if argumentos.comando == "demo" or (argumentos.comando == "servir" and modo_demo):
        return servir_demo()
    return servir_producao() if argumentos.comando == "servir" else sincronizar()


def verificar_demo() -> int:
    # O cliente de testes do Starlette avisa que vai trocar de biblioteca HTTP; não afeta a demo.
    warnings.filterwarnings("ignore", message="Using `httpx`")
    from src.demo.verificacao import verificar

    with TemporaryDirectory(prefix="portal-demo-", ignore_cleanup_errors=True) as pasta:
        return verificar(Path(pasta))


def servir_demo() -> int:
    from src.app import criar_app
    from src.demo.ambiente import montar_demo
    from src.demo.dados import SENHA_DEMO, USUARIOS

    shutil.rmtree(PASTA_DEMO, ignore_errors=True)
    if (PASTA_DEMO / "portal.db").exists():
        raise ConfiguracaoException("A demo já está em execução. Encerre a outra antes de subir de novo.")
    configurar_logs(PASTA_DEMO / "logs")
    ambiente = montar_demo(PASTA_DEMO, navegador_pdf=settings.navegador_pdf())
    config = settings.carregar_api(docs_ativas=True)
    print(f"Demo em http://{config.host}:{config.porta} (documentação em /api/docs)")
    print(f"Usuários (senha {SENHA_DEMO}): {', '.join(usuario.login.lower() for usuario, _ in USUARIOS)}")
    print(f"E-mails gravados em {ambiente.pasta_emails}")
    return _subir(criar_app(ambiente.container, config), config)


def servir_producao() -> int:
    from src.app import criar_app
    from src.bootstrap import montar_producao

    configurar_logs(RAIZ / "logs")
    negocio = settings.carregar_negocio()
    config = settings.carregar_api()
    return _subir(criar_app(montar_producao(negocio), config, negocio.minutos_sincronizacao), config)


def sincronizar() -> int:
    from src.bootstrap import montar_producao

    configurar_logs(RAIZ / "logs")
    resumo = montar_producao(settings.carregar_negocio()).sincronizacao.sincronizar()
    print("\n".join(f"{campo}: {valor}" for campo, valor in resumo.items()))
    return 0


def _subir(app: object, config: settings.ConfigApi) -> int:
    import uvicorn

    uvicorn.run(app, host=config.host, port=config.porta, server_header=False, access_log=False)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except PortalException as erro:
        print(f"Erro: {erro.message}", file=sys.stderr)
        sys.exit(1)
