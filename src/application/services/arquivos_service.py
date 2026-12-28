import logging
from pathlib import PurePosixPath
from typing import Any

from src.application.ports.arquivos import AuditoriaArquivosRepository, CompartilhamentoArquivos
from src.domain.entities.arquivo import EventoAuditoriaArquivo
from src.domain.entities.arquivo_recebido import ArquivoRecebido
from src.domain.entities.usuario import AuthenticatedUser
from src.shared.exception import PortalException
from src.shared.tempo import Relogio
from src.shared.tipos_arquivo import EXTENSOES_BLOQUEADAS, extensao

logger = logging.getLogger("portal.arquivos.auditoria")


class ArquivosService:
    MAXIMO_ARQUIVOS = 20

    def __init__(
        self, client: CompartilhamentoArquivos, auditoria: AuditoriaArquivosRepository, relogio: Relogio
    ) -> None:
        self.client = client
        self.auditoria = auditoria
        self.relogio = relogio

    def listar_arquivos(self, caminho: str) -> dict[str, Any]:
        caminho_validado = self._validar_caminho_minimo(caminho, "consultar arquivos")
        arquivos = self.client.listar(caminho_validado)
        return {
            "status": "sucesso",
            "quantidade": len(arquivos),
            "caminho_consultado": caminho_validado,
            "arquivos": arquivos,
        }

    def navegar(self, caminho: str) -> dict[str, Any]:
        caminho_atual, itens = self.client.navegar(self._validar_caminho_minimo(caminho, "buscar pastas"))
        return {"status": "sucesso", "caminho_atual": caminho_atual, "itens": itens}

    def carregar_arquivos(
        self, arquivos: list[ArquivoRecebido], pasta_destino: str, current_user: AuthenticatedUser, host_origem: str
    ) -> dict[str, Any]:
        if not arquivos:
            raise PortalException("Nenhum arquivo foi enviado.")
        if len(arquivos) > self.MAXIMO_ARQUIVOS:
            raise PortalException(f"Envie no máximo {self.MAXIMO_ARQUIVOS} arquivos por vez.")
        destino_validado = self._validar_caminho_minimo(pasta_destino, "importar arquivos")
        destinos = self.client.resolver_destinos([arquivo.nome for arquivo in arquivos], destino_validado)
        for nome in (*destinos, *(arquivo.nome for arquivo in arquivos)):
            if extensao(nome) in EXTENSOES_BLOQUEADAS:
                raise PortalException(f"Tipo de arquivo não permitido: {extensao(nome)}", status_code=415)

        gravados, eventos = [], []
        try:
            for arquivo, destino in zip(arquivos, destinos, strict=True):
                gravados.append(self.client.salvar(destino, arquivo.conteudo))
                eventos.append(
                    self._montar_evento(
                        "UPLOAD", current_user, host_origem, destino_validado, destino, arquivo.nome, len(arquivo.conteudo)
                    )
                )
        finally:
            # Se um arquivo falhar no meio, os que já foram gravados continuam auditados.
            self._registrar_auditoria(eventos)
        return {
            "status": "sucesso",
            "mensagem": "Arquivo(s) carregado(s) com sucesso.",
            "caminho_destino": destino_validado,
            "arquivos": gravados,
        }

    def baixar_arquivo(
        self, caminho_arquivo: str, current_user: AuthenticatedUser, host_origem: str
    ) -> tuple[str, bytes]:
        caminho_validado = self._validar_caminho_minimo(caminho_arquivo, "baixar arquivos")
        caminho_completo, conteudo = self.client.ler(caminho_validado)
        nome = PurePosixPath(caminho_completo).name
        self._registrar_auditoria(
            [
                self._montar_evento(
                    "DOWNLOAD", current_user, host_origem, caminho_validado, caminho_completo, nome, len(conteudo)
                )
            ]
        )
        return nome, conteudo

    def _validar_caminho_minimo(self, caminho: str, acao: str) -> str:
        normalizado = caminho.strip().replace("\\", "/")
        if not normalizado.startswith("//") or not normalizado.strip("/"):
            raise PortalException(f"Informe ao menos o caminho base no formato //servidor para {acao}.")
        return f"//{normalizado.strip('/')}"

    def _montar_evento(
        self,
        tp_operacao: str,
        current_user: AuthenticatedUser,
        host_origem: str,
        caminho_informado: str,
        caminho_completo: str,
        nm_arquivo_original: str,
        tamanho_bytes: int,
    ) -> EventoAuditoriaArquivo:
        servidor, compartilhamento, *relativo = caminho_completo.strip("/").split("/")
        nome_arquivo = PurePosixPath(caminho_completo).name
        return EventoAuditoriaArquivo(
            tp_operacao=tp_operacao,
            nm_login=current_user.nm_login,
            nm_colaborador=current_user.nm_colaborador,
            nu_cpf_colaborador=current_user.nu_cpf_colaborador,
            nm_funcao=current_user.nm_funcao,
            centro_custo=current_user.centro_custo,
            email=current_user.email,
            host_origem=host_origem or current_user.host,
            nm_servidor=servidor,
            nm_compartilhamento=compartilhamento,
            caminho_informado=caminho_informado,
            caminho_completo=caminho_completo,
            caminho_relativo="/".join(relativo),
            nm_arquivo=nome_arquivo,
            nm_arquivo_original=nm_arquivo_original,
            extensao=PurePosixPath(nome_arquivo).suffix[:20],
            tamanho_bytes=tamanho_bytes,
        )

    def _registrar_auditoria(self, eventos: list[EventoAuditoriaArquivo]) -> None:
        try:
            self.auditoria.registrar(eventos, self.relogio())
        except Exception:
            # O arquivo já foi entregue ou gravado: uma falha no banco não pode virar erro para o usuário.
            logger.exception("Falha ao registrar auditoria de arquivos. eventos=%s", eventos)
