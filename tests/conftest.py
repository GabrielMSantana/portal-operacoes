from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.app import criar_app
from src.config.settings import ConfigApi
from src.demo.ambiente import AmbienteDemo, montar_demo
from src.demo.dados import SENHA_DEMO
from src.demo.verificacao import RelogioFixo

AGORA = datetime(2026, 1, 15, 9, 0)

Cabecalho = Callable[[str], dict[str, str]]


@pytest.fixture
def relogio() -> RelogioFixo:
    return RelogioFixo(AGORA)


@pytest.fixture
def ambiente(tmp_path: Path, relogio: RelogioFixo) -> AmbienteDemo:
    return montar_demo(tmp_path / "demo", relogio, navegador_pdf="nunca")


@pytest.fixture
def api(ambiente: AmbienteDemo, tmp_path: Path) -> Iterator[TestClient]:
    config = ConfigApi(pasta_frontend=str(tmp_path / "sem-frontend"))
    with TestClient(criar_app(ambiente.container, config), raise_server_exceptions=False) as cliente:
        yield cliente


@pytest.fixture
def entrar(api: TestClient) -> Cabecalho:
    def _entrar(login: str, senha: str = SENHA_DEMO) -> dict[str, str]:
        resposta = api.post("/api/auth/login", json={"username": login, "password": senha})
        assert resposta.status_code == 200, resposta.text
        return {"Authorization": f"Bearer {resposta.json()['token']}"}

    return _entrar

