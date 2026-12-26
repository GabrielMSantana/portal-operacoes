from io import BytesIO
from pathlib import PurePosixPath
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

from src.domain.entities.arquivo_recebido import ArquivoRecebido
from src.shared.exception import PortalException
from src.shared.tipos_arquivo import TIPOS_POR_EXTENSAO, extensao, nome_seguro, tipo_conteudo

MAXIMO_ARQUIVOS = 5
TAMANHO_MAXIMO = 10 * 1024 * 1024
NOME_PACOTE = "evidencias-chamado.zip"


def montar_evidencia(arquivos: list[ArquivoRecebido]) -> dict[str, Any]:
    """Um arquivo é guardado como veio; dois ou mais viram um ZIP, porque o chamado tem uma evidência só."""
    enviados = [arquivo for arquivo in arquivos if arquivo.conteudo]
    if not enviados:
        return {}
    if len(enviados) > MAXIMO_ARQUIVOS:
        raise PortalException(f"Envie no máximo {MAXIMO_ARQUIVOS} arquivos de evidência.")

    nomes = _nomes_unicos(enviados)
    for nome, arquivo in zip(nomes, enviados, strict=True):
        if extensao(nome) not in TIPOS_POR_EXTENSAO:
            raise PortalException(f"Tipo de arquivo não aceito como evidência: {nome}", status_code=415)
        if len(arquivo.conteudo) > TAMANHO_MAXIMO:
            raise PortalException("Cada evidência deve ter no máximo 10 MB.", status_code=413)

    if len(enviados) == 1:
        return _descrever(nomes[0], enviados[0].conteudo)
    pacote = BytesIO()
    with ZipFile(pacote, "w", compression=ZIP_DEFLATED) as arquivo_zip:
        for nome, arquivo in zip(nomes, enviados, strict=True):
            arquivo_zip.writestr(nome, arquivo.conteudo)
    return _descrever(NOME_PACOTE, pacote.getvalue())


def _descrever(nome: str, conteudo: bytes) -> dict[str, Any]:
    return {
        "evidencia": conteudo,
        "evidencia_mime": tipo_conteudo(nome),
        "evidencia_nome": nome,
        "evidencia_tamanho": len(conteudo),
    }


def _nomes_unicos(arquivos: list[ArquivoRecebido]) -> list[str]:
    """Dois arquivos com o mesmo nome se sobrescreveriam ao extrair o ZIP."""
    usados: set[str] = set()
    nomes = []
    for indice, arquivo in enumerate(arquivos, start=1):
        nome = nome_seguro(arquivo.nome, f"evidencia-{indice}")
        caminho = PurePosixPath(nome)
        candidato, copia = nome, 2
        while candidato.lower() in usados:
            candidato = f"{caminho.stem} ({copia}){caminho.suffix}"
            copia += 1
        usados.add(candidato.lower())
        nomes.append(candidato)
    return nomes
