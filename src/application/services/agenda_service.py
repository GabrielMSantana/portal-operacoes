import re
from datetime import date, time
from html import escape
from typing import Any

from src.application.ports.agenda import AgendaRepository
from src.application.ports.mensageria import EnviadorEmail, GeradorPdf
from src.domain.entities.arquivo_recebido import AnexoEmail, ArquivoRecebido
from src.schemas.agenda import AgendaParticipanteRequest, AgendaPendenciaRequest, AgendaRequest
from src.shared.exception import NaoEncontradoException, PortalException
from src.shared.html_seguro import limpar_documento, limpar_texto_rico
from src.shared.tempo import Relogio, texto_data, texto_data_hora, texto_hora
from src.shared.tipos_arquivo import EXTENSOES_BLOQUEADAS, extensao, nome_seguro, tipo_conteudo


class AgendaService:
    VALID_STATUS = {"AGENDADA", "REALIZADA", "CANCELADA", "REAGENDADA", "APAGADA"}
    VALID_STATUS_PENDENCIA = {"PENDENTE", "RESOLVIDA"}
    TIPOS_PARTICIPANTE = {"INTERNO", "EXTERNO"}
    MAXIMO_DESTINATARIOS = 20
    MAXIMO_ANEXOS = 5

    def __init__(
        self,
        repository: AgendaRepository,
        email_service: EnviadorEmail,
        gerador_pdf: GeradorPdf,
        relogio: Relogio,
        destinatarios_padrao: str,
    ) -> None:
        self.repository = repository
        self.email_service = email_service
        self.gerador_pdf = gerador_pdf
        self.relogio = relogio
        self.destinatarios_padrao = destinatarios_padrao

    def listar(self) -> list[dict[str, Any]]:
        return [self._map_item(item) for item in self.repository.listar()]

    def listar_carteiras(self) -> list[dict[str, Any]]:
        return self.repository.listar_carteiras()

    def criar(self, payload: AgendaRequest, login: str) -> dict[str, Any]:
        agenda_id = self.repository.criar(self._normalize_payload(payload), login, self.relogio())
        return self._buscar(agenda_id)

    def atualizar(self, agenda_id: int, payload: AgendaRequest, login: str) -> dict[str, Any]:
        if not self.repository.atualizar(agenda_id, self._normalize_payload(payload), login, self.relogio()):
            raise NaoEncontradoException("Agendamento não encontrado.")
        return self._buscar(agenda_id)

    def excluir(self, agenda_id: int, login: str) -> None:
        if not self.repository.excluir(agenda_id, login, self.relogio()):
            raise NaoEncontradoException("Agendamento não encontrado.")

    def listar_pendencias_abertas_usuario(self, login: str) -> list[dict[str, Any]]:
        return [self._map_datas(item) for item in self.repository.listar_pendencias_abertas(login)]

    def resolver_pendencia(self, agenda_id: int, pendencia_id: int, login: str) -> dict[str, Any]:
        if not self.repository.resolver_pendencia(agenda_id, pendencia_id, login, self.relogio()):
            raise NaoEncontradoException("Pendência não encontrada.")
        return self._buscar(agenda_id)

    def enviar_ata_por_email(
        self,
        agenda_id: int,
        html: str,
        login: str,
        anexos_extras: list[ArquivoRecebido],
        pdf_ata: bytes | None,
        destinatarios_raw: str | None,
    ) -> dict[str, Any]:
        agenda = self._buscar(agenda_id)
        informados = bool((destinatarios_raw or "").strip())
        destinatarios = self._parse_destinatarios(destinatarios_raw if informados else self.destinatarios_padrao)
        anexos = self._montar_anexos(anexos_extras)
        if pdf_ata and not pdf_ata.startswith(b"%PDF-"):
            raise PortalException("O arquivo da ata não é um PDF válido.", status_code=415)

        pdf = pdf_ata or self.gerador_pdf.gerar_ata(limpar_documento(html), agenda)
        # Sem quebras de linha: o assunto vai para o cabeçalho do e-mail.
        carteira = " ".join(agenda["carteira"].split())
        self.email_service.enviar_html(
            destinatarios,
            f"Ata da reunião - {carteira}",
            self._montar_email_ata(carteira, agenda["date"]),
            [AnexoEmail(f"ata-reuniao-{agenda_id}.pdf", pdf, "application/pdf"), *anexos],
        )
        agora = self.relogio()
        self.repository.registrar_envio_ata(agenda_id, login, agora)
        return {
            "mensagem": "Ata enviada com sucesso.",
            "destino": "destinatários selecionados" if informados else "diretoria/gerência",
            "total_destinatarios": len(destinatarios),
            "enviado_em": texto_data_hora(agora),
            "enviado_em_formatado": agora.strftime("%d/%m/%Y %H:%M"),
        }

    def gerar_pdf_ata(self, agenda_id: int, html: str) -> bytes:
        return self.gerador_pdf.gerar_ata(limpar_documento(html), self._buscar(agenda_id))

    def gerar_pdf_relatorio(self, html: str) -> bytes:
        return self.gerador_pdf.gerar_relatorio(limpar_documento(html))

    def _buscar(self, agenda_id: int) -> dict[str, Any]:
        item = self.repository.buscar(agenda_id)
        if not item:
            raise NaoEncontradoException("Agendamento não encontrado.")
        return self._map_item(item)

    def _normalize_payload(self, payload: AgendaRequest) -> dict[str, Any]:
        carteira = payload.carteira.strip()
        motivo_visita = limpar_texto_rico(payload.motivo_visita)
        if not carteira:
            raise PortalException("Carteira é obrigatória.")
        if not motivo_visita:
            raise PortalException("Motivo da visita é obrigatório.")
        return {
            "dia": self._normalize_dia(payload.date),
            "horario_entrada": self._normalize_horario(payload.horario_entrada),
            "horario_saida": self._normalize_horario(payload.horario_saida),
            "carteira": carteira,
            "local_visita": self._normalize_optional_text(payload.local_visita),
            "motivo_visita": motivo_visita,
            "status_visita": self._normalize_status(payload.status_visita),
            "resumo_visita": self._normalize_rich_text(payload.resumo_visita),
            "o_que_foi_feito": self._normalize_rich_text(payload.o_que_foi_feito),
            "observacoes": self._normalize_rich_text(payload.observacoes),
            "pendencias": self._normalize_pendencias(payload.pendencias),
            "participantes": self._normalize_participantes(payload.participantes),
        }

    def _normalize_dia(self, value: str) -> str:
        try:
            return date.fromisoformat(value.strip()).isoformat()
        except ValueError as exc:
            raise PortalException("Data inválida. Use o formato YYYY-MM-DD.") from exc

    def _normalize_horario(self, value: str) -> str:
        try:
            return time.fromisoformat(value.strip()).strftime("%H:%M:%S")
        except ValueError as exc:
            raise PortalException("Horário inválido. Use o formato HH:MM ou HH:MM:SS.") from exc

    def _normalize_status(self, value: str | None) -> str:
        status = (value or "AGENDADA").strip().upper()
        if status not in self.VALID_STATUS:
            raise PortalException("Status da visita inválido.")
        return status

    def _normalize_optional_text(self, value: str | None) -> str | None:
        return (value or "").strip() or None

    def _normalize_rich_text(self, value: str | None) -> str | None:
        return limpar_texto_rico(value or "") or None

    def _normalize_pendencias(self, values: list[AgendaPendenciaRequest]) -> list[dict[str, Any]]:
        pendencias = []
        for item in values:
            descricao = self._normalize_optional_text(item.descricao)
            if not descricao:
                continue
            status = (item.status_pendencia or "PENDENTE").strip().upper()
            pendencias.append(
                {
                    "id": item.id,
                    "descricao": descricao,
                    "responsavel": self._normalize_optional_text(item.responsavel),
                    "observacao": self._normalize_optional_text(item.observacao),
                    "status_pendencia": status if status in self.VALID_STATUS_PENDENCIA else "PENDENTE",
                }
            )
        return pendencias

    def _normalize_participantes(self, values: list[AgendaParticipanteRequest]) -> list[dict[str, Any]]:
        participantes = []
        for item in values:
            nome = self._normalize_optional_text(item.nome)
            if not nome:
                continue
            tipo = item.tipo.strip().upper()
            if tipo not in self.TIPOS_PARTICIPANTE:
                raise PortalException("Tipo de participante inválido.")
            participantes.append(
                {
                    "tipo": tipo,
                    "nome": nome,
                    "area_cargo": self._normalize_optional_text(item.area_cargo),
                    "observacao": self._normalize_optional_text(item.observacao),
                }
            )
        return participantes

    def _parse_destinatarios(self, raw: str | None) -> list[str]:
        emails: list[str] = []
        for item in re.split(r"[,;\s]+", raw or ""):
            email = item.lower()
            if not email or email in emails:
                continue
            if not re.fullmatch(r"[^@\s<>\"]+@[^@\s<>\"]+\.[^@\s<>\"]+", email):
                raise PortalException(f"E-mail inválido para envio da ata: {email}")
            emails.append(email)
        if not emails:
            raise PortalException("Informe ao menos um destinatário para envio da ata.")
        if len(emails) > self.MAXIMO_DESTINATARIOS:
            raise PortalException(f"Informe no máximo {self.MAXIMO_DESTINATARIOS} destinatários para envio da ata.")
        return emails

    def _montar_anexos(self, arquivos: list[ArquivoRecebido]) -> list[AnexoEmail]:
        enviados = [arquivo for arquivo in arquivos if arquivo.conteudo]
        if len(enviados) > self.MAXIMO_ANEXOS:
            raise PortalException(f"Envie no máximo {self.MAXIMO_ANEXOS} anexos complementares.")
        anexos = []
        for arquivo in enviados:
            nome = nome_seguro(arquivo.nome, "anexo")
            if extensao(nome) in EXTENSOES_BLOQUEADAS:
                raise PortalException(f"Tipo de arquivo não aceito como anexo: {nome}", status_code=415)
            anexos.append(AnexoEmail(nome, arquivo.conteudo, tipo_conteudo(nome)))
        return anexos

    def _montar_email_ata(self, carteira: str, data_reuniao: str) -> str:
        data_formatada = date.fromisoformat(data_reuniao).strftime("%d/%m/%Y")
        return f"""
        <p>Prezados,</p>

        <p>
            Segue em anexo a ata da reunião referente à carteira <strong>{escape(carteira)}</strong>,
            realizada em <strong>{data_formatada}</strong>, conforme registro no Portal de Operações.
        </p>

        <p>
            O documento contempla os principais pontos discutidos, deliberações, participantes
            e eventuais encaminhamentos registrados durante a reunião.
        </p>
        """

    def _map_item(self, item: dict[str, Any]) -> dict[str, Any]:
        return {
            **self._map_datas(item),
            "updated_at": texto_data_hora(item["updated_at"]) or None,
            "data_envio_ata": texto_data_hora(item["data_envio_ata"]) or None,
            "pendencias": [
                {**pendencia, "data_resolucao": texto_data_hora(pendencia["data_resolucao"]) or None}
                for pendencia in item["pendencias"]
            ],
        }

    def _map_datas(self, item: dict[str, Any]) -> dict[str, Any]:
        return {
            **item,
            "date": texto_data(item["date"]),
            "horario_entrada": texto_hora(item["horario_entrada"]),
            "horario_saida": texto_hora(item["horario_saida"]),
            "created_at": texto_data_hora(item["created_at"]),
        }
