from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from src.application.services.painel_emails_service import PainelEmailsService
from src.infrastructure.dependencies.access_groups import EMAIL_DASHBOARD_GROUPS
from src.infrastructure.dependencies.auth import require_any_group
from src.schemas.emails import DashboardEmailResponse, FiltrosEmailResponse

router = APIRouter(
    prefix="/emails",
    tags=["emails"],
    dependencies=[Depends(require_any_group(*EMAIL_DASHBOARD_GROUPS))],
)


def get_service(request: Request) -> PainelEmailsService:
    return request.app.state.container.painel_emails


Service = Annotated[PainelEmailsService, Depends(get_service)]


@router.get("/filtros", summary="Filtros do painel de e-mails")
def filtros(service: Service) -> FiltrosEmailResponse:
    return FiltrosEmailResponse(**service.listar_filtros())


@router.get("/dashboard", summary="Painel de e-mails")
def dashboard(
    service: Service,
    inicio: date | None = None,
    fim: date | None = None,
    carteira: str | None = None,
    grupo: str | None = None,
    canal: str | None = None,
    status: str | None = None,
    include_details: bool = False,
) -> DashboardEmailResponse:
    hoje = service.hoje()
    return DashboardEmailResponse(
        **service.consultar_dashboard(
            inicio or hoje, fim or hoje, carteira, grupo, canal, status, include_details
        )
    )
