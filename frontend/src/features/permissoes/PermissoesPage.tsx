import { useEffect, useState } from "react";

import Modal from "@/components/modals/Modal";
import DataTable from "@/components/tables/DataTable";
import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import PageHeader from "@/components/ui/PageHeader";
import { formatCpf } from "@/lib/format";
import { getApiError } from "@/services/httpClient";
import {
  atualizarPermissoesUsuario,
  listarGrupos,
  listarUsuariosPermissoes,
  type GrupoPortal,
  type UsuarioPermissao,
} from "@/services/usuariosApi";

export default function PermissoesPage() {
  const [grupos, setGrupos] = useState<GrupoPortal[]>([]);
  const [usuarios, setUsuarios] = useState<UsuarioPermissao[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [selectedUser, setSelectedUser] = useState<UsuarioPermissao | null>(null);
  const [email, setEmail] = useState("");
  const [selectedGroups, setSelectedGroups] = useState<string[]>([]);
  const [feedback, setFeedback] = useState<{ type: "success" | "danger"; message: string } | null>(null);

  useEffect(() => {
    void load();
  }, []);

  async function load() {
    setLoading(true);
    try {
      const [gruposData, usuariosData] = await Promise.all([listarGrupos(), listarUsuariosPermissoes()]);
      setGrupos(gruposData);
      setUsuarios(usuariosData);
      setFeedback(null);
    } catch (error) {
      setFeedback({ type: "danger", message: getApiError(error, "Falha ao carregar permissões.") });
    } finally {
      setLoading(false);
    }
  }

  function openUser(user: UsuarioPermissao) {
    setSelectedUser(user);
    setEmail(user.email || "");
    setSelectedGroups(user.grupos);
  }

  function toggleGroup(groupName: string) {
    setSelectedGroups((current) =>
      current.includes(groupName) ? current.filter((item) => item !== groupName) : [...current, groupName],
    );
  }

  async function handleSave() {
    if (!selectedUser) return;

    setSaving(true);
    try {
      const data = await atualizarPermissoesUsuario(selectedUser.id_usuario, {
        email_usuario: email,
        permissoes_usuario: selectedGroups,
      });

      setUsuarios((current) =>
        current.map((item) =>
          item.id_usuario === selectedUser.id_usuario ? { ...item, email, grupos: [...selectedGroups] } : item,
        ),
      );
      setFeedback({ type: "success", message: data.mensagem });
      setSelectedUser(null);
    } catch (error) {
      setFeedback({ type: "danger", message: getApiError(error, "Falha ao atualizar permissões.") });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="stack-lg">
      <FeedbackToastBridge feedback={feedback} successTitle="Permissões atualizadas" errorTitle="Falha nas permissões" />
      <PageHeader
        eyebrow="Administração"
        title="Permissões de usuários"
        description="Ajuste e-mail e grupos de acesso para manter a governança do portal."
      />

      <section className="surface-card">
        <div className="section-header">
          <div>
            <p className="eyebrow">Usuários</p>
            <h2>Gerencie perfis cadastrados</h2>
          </div>
        </div>

        {loading ? (
          <div className="page-loader" role="status">
            Carregando usuários...
          </div>
        ) : (
          <DataTable
            title="Monitore usuários e status"
            exportFileName="permissoes-usuarios.csv"
            data={usuarios}
            rowKey={(row) => row.id_usuario}
            searchPlaceholder="Buscar usuário"
            initialSortDirection="asc"
            columns={[
              { id: "nome", title: "Nome", accessor: (row) => row.nm_colaborador, sortable: true },
              { id: "login", title: "Usuário", accessor: (row) => row.nm_login, sortable: true },
              {
                id: "status",
                title: "Status",
                accessor: (row) => row.status,
                render: (row) => <span className={`badge${row.status === "ATIVO" ? "" : " badge--warning"}`}>{row.status}</span>,
              },
              { id: "grupos", title: "Grupos", accessor: (row) => row.grupos.join(", ") || "-" },
              {
                id: "acoes",
                title: "Perfil",
                accessor: (row) => row.id_usuario,
                exportable: false,
                render: (row) => (
                  <button
                    className="button button--secondary"
                    type="button"
                    aria-label={`Editar ${row.nm_colaborador}`}
                    onClick={() => openUser(row)}
                  >
                    Editar
                  </button>
                ),
              },
            ]}
          />
        )}
      </section>

      <Modal
        open={!!selectedUser}
        onClose={() => setSelectedUser(null)}
        title="Perfil do usuário"
        description="Atualize e-mail e grupos liberados para manter o acesso aderente."
      >
        {selectedUser ? (
          <div className="stack-lg">
            <div className="info-grid">
              <article className="info-card">
                <span>Nome</span>
                <strong>{selectedUser.nm_colaborador}</strong>
              </article>
              <article className="info-card">
                <span>Login</span>
                <strong>{selectedUser.nm_login}</strong>
              </article>
              <article className="info-card">
                <span>CPF</span>
                <strong>{formatCpf(selectedUser.nu_cpf_colaborador)}</strong>
              </article>
              <article className="info-card">
                <span>Função</span>
                <strong>{selectedUser.nm_funcao}</strong>
              </article>
              <article className="info-card">
                <span>Centro de custo</span>
                <strong>{selectedUser.centro_custo}</strong>
              </article>
              <article className="info-card">
                <span>Status</span>
                <strong>{selectedUser.status}</strong>
              </article>
            </div>

            <label className="field">
              <span>E-mail</span>
              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="usuario@example.com"
              />
            </label>

            <fieldset className="field">
              <legend>Grupos liberados</legend>
              <div className="checkbox-grid">
                {grupos.map((grupo) => (
                  <label key={grupo.id_grupo} className="checkbox-card">
                    <input
                      type="checkbox"
                      checked={selectedGroups.includes(grupo.nm_grupo)}
                      onChange={() => toggleGroup(grupo.nm_grupo)}
                    />
                    <span>{grupo.nm_grupo}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="toolbar">
              <button className="button button--ghost-neutral" type="button" onClick={() => setSelectedUser(null)}>
                Fechar
              </button>
              <button className="button" type="button" disabled={saving} onClick={handleSave}>
                {saving ? "Salvando..." : "Atualizar"}
              </button>
            </div>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
