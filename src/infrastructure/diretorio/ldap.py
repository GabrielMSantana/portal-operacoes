import ssl
from typing import Any

from src.config.settings import ConfigLdap
from src.domain.cpf import normalizar_cpf
from src.domain.entities.colaborador_ativo import ColaboradorAtivo
from src.domain.grupos_automaticos import normalizar_texto
from src.shared.exception import IntegracaoException


class DiretorioLdap:
    """Lê as contas ativas do Active Directory por LDAPS, com busca paginada. Nunca escreve no diretório."""

    # Pessoas com a conta habilitada (o bit 2 de userAccountControl marca conta desabilitada).
    FILTRO = "(&(objectCategory=person)(objectClass=user)(!(userAccountControl:1.2.840.113556.1.4.803:=2)))"
    TAMANHO_PAGINA = 500
    TIMEOUT_SEGUNDOS = 30

    def __init__(self, config: ConfigLdap) -> None:
        import ldap3  # carregado só na produção

        self._ldap3 = ldap3
        self._config = config

    def listar_colaboradores_ativos(self) -> list[ColaboradorAtivo]:
        atributo_cpf = self._config.atributo_cpf
        atributos = ["sAMAccountName", "displayName", "title", "department", "company", "mail", atributo_cpf]
        try:
            with self._conectar() as conexao:
                entradas = list(
                    conexao.extend.standard.paged_search(
                        search_base=self._config.base,
                        search_filter=self.FILTRO,
                        search_scope=self._ldap3.SUBTREE,
                        attributes=atributos,
                        paged_size=self.TAMANHO_PAGINA,
                        generator=True,
                    )
                )
        except self._ldap3.core.exceptions.LDAPException as exc:
            raise IntegracaoException("Falha ao consultar o diretório de usuários.") from exc
        return [
            self._montar_colaborador(entrada["attributes"], atributo_cpf)
            for entrada in entradas
            if entrada.get("type") == "searchResEntry"
        ]

    def _conectar(self) -> Any:
        tls = self._ldap3.Tls(validate=ssl.CERT_REQUIRED)
        servidor = self._ldap3.Server(
            self._config.servidor, use_ssl=True, tls=tls, connect_timeout=self.TIMEOUT_SEGUNDOS
        )
        return self._ldap3.Connection(
            servidor,
            user=self._config.usuario,
            password=self._config.senha,
            read_only=True,
            auto_bind=True,
            raise_exceptions=True,
            receive_timeout=self.TIMEOUT_SEGUNDOS,
        )

    def _montar_colaborador(self, atributos: Any, atributo_cpf: str) -> ColaboradorAtivo:
        def texto(nome: str) -> str:
            valor = atributos.get(nome) or ""
            return str(valor[0] if isinstance(valor, list) and valor else valor or "").strip()

        funcao = normalizar_texto(texto("title"))
        return ColaboradorAtivo(
            nome=normalizar_texto(texto("displayName")),
            cpf=normalizar_cpf(texto(atributo_cpf)),
            login=texto("sAMAccountName").upper(),
            nm_funcao=funcao,
            desc_funcao=funcao,
            centro_custo=normalizar_texto(texto("department")),
            centro_custo_2=normalizar_texto(texto("company")),
            email=texto("mail").lower(),
        )
