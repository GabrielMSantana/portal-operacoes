from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile, status

from src.application.services.agenda_service import AgendaService
from src.infrastructure.dependencies.access_groups import AGENDA_GROUPS
from src.infrastructure.dependencies.auth import UsuarioAtual, require_any_group
from src.infrastructure.dependencies.uploads import ler_upload, ler_uploads
from src.schemas.agenda import (
    AGENDA_HTML_MAX_LENGTH,
    AgendaAtaEmailRequest,
    AgendaCarteiraResponse,
    AgendaPendenciaAbertaResponse,
    AgendaRequest,
    AgendaResponse,
    EnvioAtaResponse,
)
from src.shared.tipos_arquivo import cabecalho_download

LIMITE_PDF_MB = 20
LIMITE_ANEXO_MB = 10

router = APIRouter(
    prefix="/agenda",
    tags=["agenda"],
    dependencies=[Depends(require_any_group(*AGENDA_GROUPS))],
)


def get_service(request: Request) -> AgendaService:
    return request.app.state.container.agenda


Service = Annotated[AgendaService, Depends(get_service)]


@router.get("/notas", summary="Listagem de agendamentos")
def listar_agendamentos(service: Service) -> list[AgendaResponse]:
    return [AgendaResponse(**item) for item in service.listar()]


@router.get("/carteiras", summary="Listagem de carteiras da agenda")
def listar_carteiras(service: Service) -> list[AgendaCarteiraResponse]:
    return [AgendaCarteiraResponse(**item) for item in service.listar_carteiras()]


@router.get("/pendencias-abertas", summary="Pendências abertas do usuário")
def listar_pendencias_abertas(service: Service, current_user: UsuarioAtual) -> list[AgendaPendenciaAbertaResponse]:
    return [
        AgendaPendenciaAbertaResponse(**item)
        for item in service.listar_pendencias_abertas_usuario(current_user.nm_login)
    ]


@router.post("/notas", summary="Criação de agendamento", status_code=status.HTTP_201_CREATED)
def criar_agendamento(body: AgendaRequest, service: Service, current_user: UsuarioAtual) -> AgendaResponse:
    return AgendaResponse(**service.criar(body, current_user.nm_login))


@router.put("/notas/{agenda_id}", summary="Atualização de agendamento")
def atualizar_agendamento(
    agenda_id: int, body: AgendaRequest, service: Service, current_user: UsuarioAtual
) -> AgendaResponse:
    return AgendaResponse(**service.atualizar(agenda_id, body, current_user.nm_login))


@router.delete("/notas/{agenda_id}", summary="Exclusão de agendamento", status_code=status.HTTP_204_NO_CONTENT)
def excluir_agendamento(agenda_id: int, service: Service, current_user: UsuarioAtual) -> None:
    service.excluir(agenda_id, current_user.nm_login)


@router.patch("/notas/{agenda_id}/pendencias/{pendencia_id}/resolver", summary="Resolução de pendência")
def resolver_pendencia_agendamento(
    agenda_id: int, pendencia_id: int, service: Service, current_user: UsuarioAtual
) -> AgendaResponse:
    return AgendaResponse(**service.resolver_pendencia(agenda_id, pendencia_id, current_user.nm_login))


# O limite padrão de um campo de formulário é 1 MB; a ata pode trazer imagens embutidas no HTML.
@router.post(
    "/notas/{agenda_id}/enviar-ata",
    summary="Envio da ata por e-mail",
    form_limits={"max_part_size": AGENDA_HTML_MAX_LENGTH},
)
def enviar_ata_agendamento(
    agenda_id: int,
    service: Service,
    current_user: UsuarioAtual,
    html: Annotated[str, Form()],
    destinatarios: Annotated[str | None, Form()] = None,
    pdf_ata: Annotated[UploadFile | None, File()] = None,
    arquivos: Annotated[list[UploadFile] | None, File()] = None,
) -> EnvioAtaResponse:
    pdf = ler_upload(pdf_ata, LIMITE_PDF_MB).conteudo if pdf_ata else None
    anexos = ler_uploads(arquivos, LIMITE_ANEXO_MB, service.MAXIMO_ANEXOS)
    return EnvioAtaResponse(
        **service.enviar_ata_por_email(agenda_id, html, current_user.nm_login, anexos, pdf, destinatarios)
    )


@router.post("/notas/{agenda_id}/ata-pdf", summary="Geração do PDF da ata", response_class=Response)
def gerar_pdf_ata_agendamento(agenda_id: int, body: AgendaAtaEmailRequest, service: Service) -> Response:
    return _resposta_pdf(service.gerar_pdf_ata(agenda_id, body.html), f"ata-reuniao-{agenda_id}.pdf")


@router.post("/relatorio-pdf", summary="Geração do PDF do relatório de visitas", response_class=Response)
def gerar_pdf_relatorio_agenda(body: AgendaAtaEmailRequest, service: Service) -> Response:
    return _resposta_pdf(service.gerar_pdf_relatorio(body.html), "relatorio-visitas.pdf")


def _resposta_pdf(conteudo: bytes, nome: str) -> Response:
    return Response(
        content=conteudo, media_type="application/pdf", headers={"Content-Disposition": cabecalho_download(nome)}
    )
