import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import { useAuth } from "@/contexts/AuthContext";
import { confirmarRecuperacaoSenha, consultarRecuperacaoSenha, recuperarSenha } from "@/services/authApi";
import { getApiError } from "@/services/httpClient";

import AuthLayout from "./AuthLayout";

export default function RecuperarSenhaPage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const [cpfSolicitacao, setCpfSolicitacao] = useState("");
  const [token, setToken] = useState("");
  const [novaSenha, setNovaSenha] = useState("");
  const [confirmacao, setConfirmacao] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [cpfVerificado, setCpfVerificado] = useState(false);
  const [lookupLoading, setLookupLoading] = useState(false);
  const [tokenEnviado, setTokenEnviado] = useState(false);
  const [requestLoading, setRequestLoading] = useState(false);
  const [confirmLoading, setConfirmLoading] = useState(false);
  const cpfValue = cpfSolicitacao.trim();
  const tokenValue = token.trim();
  const novaSenhaValue = novaSenha.trim();
  const confirmacaoValue = confirmacao.trim();
  const canLookup = cpfValue.length === 11;
  const canRequestToken = Boolean(cpfVerificado && canLookup);
  const canConfirmRecovery = Boolean(canLookup && tokenValue && novaSenhaValue && confirmacaoValue);
  const stepInstruction = tokenEnviado
    ? "Preencha o token recebido por e-mail, defina a nova senha e conclua a redefinição da conta."
    : cpfVerificado
      ? "Envie o token para o e-mail do cadastro e libere a etapa de redefinição da senha."
      : "Informe o CPF do cadastro para iniciar a recuperação do acesso.";

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  async function handleRecoveryLookup(event: FormEvent) {
    event.preventDefault();
    if (!canLookup) {
      setCpfVerificado(false);
      setTokenEnviado(false);
      setMessage("");
      setError("Informe um CPF válido com 11 dígitos.");
      return;
    }
    setLookupLoading(true);
    setError("");
    setMessage("");
    setTokenEnviado(false);
    try {
      const result = await consultarRecuperacaoSenha(cpfValue);
      setCpfVerificado(true);
      setMessage(result.mensagem);
    } catch (requestError) {
      setCpfVerificado(false);
      setError(getApiError(requestError, "Falha ao localizar o CPF informado."));
    } finally {
      setLookupLoading(false);
    }
  }

  async function handleRecoveryRequest(event: FormEvent) {
    event.preventDefault();
    if (!canRequestToken) {
      setMessage("");
      setError("Valide um CPF antes de solicitar o token.");
      return;
    }
    setRequestLoading(true);
    setError("");
    setMessage("");
    try {
      const result = await recuperarSenha(cpfValue);
      setTokenEnviado(true);
      setMessage(result.mensagem);
    } catch (requestError) {
      setTokenEnviado(false);
      setError(getApiError(requestError, "Falha ao enviar token de recuperação."));
    } finally {
      setRequestLoading(false);
    }
  }

  async function handleRecoveryConfirm(event: FormEvent) {
    event.preventDefault();
    if (!canConfirmRecovery) {
      setError("Preencha CPF, token, nova senha e confirmação para continuar.");
      return;
    }
    setConfirmLoading(true);
    setError("");
    try {
      const result = await confirmarRecuperacaoSenha({
        cpf: cpfValue,
        token: tokenValue,
        nova_senha: novaSenhaValue,
        confirmacao_nova_senha: confirmacaoValue,
      });
      navigate("/login", {
        replace: true,
        state: { successMessage: result.mensagem },
      });
    } catch (requestError) {
      setError(getApiError(requestError, "Falha ao redefinir senha com token."));
    } finally {
      setConfirmLoading(false);
    }
  }

  function handleBackToCpfStep() {
    setTokenEnviado(false);
    setCpfVerificado(false);
    setToken("");
    setNovaSenha("");
    setConfirmacao("");
    setError("");
    setMessage("");
  }

  return (
    <AuthLayout>
      <FeedbackToastBridge successMessage={message} errorMessage={error} successTitle="Recuperação em andamento" errorTitle="Falha na recuperação" />
      <div className="auth-heading">
        <p className="eyebrow">Senha</p>
        <h1>Recuperar senha</h1>
        <p className="muted">{stepInstruction}</p>
      </div>

      {!tokenEnviado ? (
        <>
          <form className="form-grid" onSubmit={handleRecoveryLookup}>
            <label className="field">
              <span>CPF para verificação</span>
              <input
                value={cpfSolicitacao}
                onChange={(event) => {
                  setCpfSolicitacao(event.target.value.replace(/\D/g, "").slice(0, 11));
                  setCpfVerificado(false);
                }}
                placeholder="00000000000"
                inputMode="numeric"
                required
              />
            </label>
            {cpfVerificado ? null : (
              <button className="button" type="submit" disabled={lookupLoading || !canLookup}>
                {lookupLoading ? "Verificando..." : "Verificar"}
              </button>
            )}
          </form>

          {cpfVerificado ? (
            <form className="form-grid" onSubmit={handleRecoveryRequest}>
              <div className="auth-actions">
                <button className="button" type="submit" disabled={requestLoading || !canRequestToken}>
                  {requestLoading ? "Enviando..." : "Enviar token por e-mail"}
                </button>
              </div>
            </form>
          ) : null}
        </>
      ) : null}

      {tokenEnviado ? (
        <form className="form-grid" onSubmit={handleRecoveryConfirm}>
          <label className="field">
            <span>Token recebido por e-mail</span>
            <input value={token} onChange={(event) => setToken(event.target.value.trim())} autoComplete="one-time-code" required />
          </label>
          <label className="field">
            <span>Nova senha</span>
            <input type="password" autoComplete="new-password" value={novaSenha} onChange={(event) => setNovaSenha(event.target.value)} required />
          </label>
          <label className="field">
            <span>Confirmação da nova senha</span>
            <input type="password" autoComplete="new-password" value={confirmacao} onChange={(event) => setConfirmacao(event.target.value)} required />
          </label>
          <div className="auth-actions auth-actions--split">
            <button className="button" type="submit" disabled={confirmLoading || !canConfirmRecovery}>
              {confirmLoading ? "Validando..." : "Redefinir senha"}
            </button>
            <button className="button button--secondary" type="button" onClick={handleBackToCpfStep}>
              Voltar para CPF
            </button>
          </div>
        </form>
      ) : null}

      <Link className="text-link" to="/login">
        Voltar para o login
      </Link>
    </AuthLayout>
  );
}
