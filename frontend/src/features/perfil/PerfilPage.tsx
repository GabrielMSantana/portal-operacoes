import { FormEvent, useEffect, useState } from "react";

import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import PageHeader from "@/components/ui/PageHeader";
import { useAuth } from "@/contexts/AuthContext";
import { formatCpf, getInitials } from "@/lib/format";
import { alterarEmail, alterarSenha } from "@/services/authApi";
import { getApiError } from "@/services/httpClient";

export default function PerfilPage() {
  const { user, updateUser } = useAuth();
  const [email, setEmail] = useState(user?.email || "");
  const [novaSenha, setNovaSenha] = useState("");
  const [confirmacao, setConfirmacao] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [emailMessage, setEmailMessage] = useState("");
  const [emailError, setEmailError] = useState("");
  const [emailLoading, setEmailLoading] = useState(false);

  useEffect(() => {
    setEmail(user?.email || "");
  }, [user?.email]);

  const initials = getInitials(user?.nm_colaborador);
  const formattedCpf = formatCpf(user?.nu_cpf_colaborador);
  const emailValue = user?.email || "-";
  const nextEmailValue = email.trim();
  const novaSenhaValue = novaSenha.trim();
  const confirmacaoValue = confirmacao.trim();
  const canSubmitEmail = Boolean(nextEmailValue);
  const canSubmitSenha = Boolean(novaSenhaValue && confirmacaoValue);

  async function handleSubmitSenha(event: FormEvent) {
    event.preventDefault();
    if (!canSubmitSenha) {
      setMessage("");
      setError("Preencha nova senha e confirmação para continuar.");
      return;
    }
    setLoading(true);
    setMessage("");
    setError("");
    try {
      const data = await alterarSenha(novaSenhaValue, confirmacaoValue);
      setMessage(data.mensagem);
      setNovaSenha("");
      setConfirmacao("");
    } catch (requestError) {
      setError(getApiError(requestError, "Falha ao alterar senha."));
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmitEmail(event: FormEvent) {
    event.preventDefault();
    if (!canSubmitEmail) {
      setEmailMessage("");
      setEmailError("Informe um e-mail válido para continuar.");
      return;
    }
    setEmailLoading(true);
    setEmailMessage("");
    setEmailError("");
    try {
      const data = await alterarEmail(nextEmailValue);
      updateUser({ email: data.email });
      setEmail(data.email);
      setEmailMessage(data.mensagem);
    } catch (requestError) {
      setEmailError(getApiError(requestError, "Falha ao atualizar e-mail."));
    } finally {
      setEmailLoading(false);
    }
  }

  return (
    <div className="stack-lg">
      <FeedbackToastBridge successMessage={emailMessage} errorMessage={emailError} successTitle="E-mail atualizado" errorTitle="Falha ao atualizar e-mail" />
      <FeedbackToastBridge successMessage={message} errorMessage={error} successTitle="Senha atualizada" errorTitle="Falha ao atualizar senha" />
      <PageHeader
        eyebrow="Perfil e segurança"
        title="Perfil do usuário"
        description="Gerencie identidade, contato e credenciais da conta em um fluxo único."
      />

      <section className="surface-card perfil-card" id="perfil">
        <div className="perfil-card__header">
          <div className="perfil-card__identity">
            <div className="perfil-card__avatar" aria-hidden="true">
              <span>{initials}</span>
            </div>
            <div className="perfil-card__identity-copy">
              <p className="eyebrow">Conta corporativa</p>
              <h2>{user?.nm_colaborador || "Usuário"}</h2>
              <p className="perfil-card__role">{user?.nm_funcao || "-"}</p>
              <p className="perfil-card__cost-center">{user?.centro_custo || "-"}</p>
              <div className="perfil-card__meta">
                <span>{emailValue}</span>
                <span>{formattedCpf}</span>
              </div>
            </div>
          </div>
        </div>

        <div className="perfil-card__section">
          <div className="perfil-card__section-heading">
            <p className="eyebrow">Resumo</p>
            <h3>Informações do usuário</h3>
          </div>

          <div className="perfil-overview-grid">
            <article className="perfil-overview-item">
              <span>Login</span>
              <strong>{user?.nm_login || "-"}</strong>
            </article>
            <article className="perfil-overview-item">
              <span>CPF</span>
              <strong>{formattedCpf}</strong>
            </article>
            <article className="perfil-overview-item">
              <span>Centro de custo</span>
              <strong>{user?.centro_custo || "-"}</strong>
            </article>
            <article className="perfil-overview-item">
              <span>Função</span>
              <strong>{user?.nm_funcao || "-"}</strong>
            </article>
            <article className="perfil-overview-item">
              <span>E-mail</span>
              <strong>{emailValue}</strong>
            </article>
          </div>
        </div>

        <div className="perfil-card__section">
          <div className="perfil-card__section-heading">
            <p className="eyebrow">Edição</p>
            <h3>Ajustes da conta</h3>
          </div>

          <div className="perfil-action-list">
            <form className="perfil-action-section" onSubmit={handleSubmitEmail}>
              <div className="perfil-action-section__header">
                <div>
                  <h3>Atualizar e-mail</h3>
                  <p>Atualize o e-mail corporativo e preserve a comunicação e a recuperação de acesso.</p>
                </div>
              </div>

              <div className="perfil-action-section__body perfil-action-section__body--single">
                <label className="field">
                  <span>E-mail</span>
                  <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
                </label>
                <button className="button" type="submit" disabled={emailLoading || !canSubmitEmail}>
                  {emailLoading ? "Salvando..." : "Atualizar e-mail"}
                </button>
              </div>
            </form>

            <form className="perfil-action-section" onSubmit={handleSubmitSenha}>
              <div className="perfil-action-section__header">
                <div>
                  <h3>Atualizar senha</h3>
                  <p>Renove a senha da conta e reduza risco operacional de acesso.</p>
                </div>
              </div>

              <div className="perfil-action-section__body">
                <label className="field">
                  <span>Nova senha</span>
                  <input type="password" autoComplete="new-password" value={novaSenha} onChange={(event) => setNovaSenha(event.target.value)} required />
                </label>
                <label className="field">
                  <span>Confirmação</span>
                  <input type="password" autoComplete="new-password" value={confirmacao} onChange={(event) => setConfirmacao(event.target.value)} required />
                </label>
                <button className="button" type="submit" disabled={loading || !canSubmitSenha}>
                  {loading ? "Salvando..." : "Atualizar senha"}
                </button>
              </div>
            </form>
          </div>
        </div>
      </section>
    </div>
  );
}
