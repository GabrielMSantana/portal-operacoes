import { FormEvent, useEffect, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import FeedbackToastBridge from "@/components/ui/FeedbackToastBridge";
import { useAuth } from "@/contexts/AuthContext";
import { session } from "@/lib/session";
import { loginPortal } from "@/services/authApi";
import { getApiError } from "@/services/httpClient";

import AuthLayout from "./AuthLayout";

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  // A mensagem só é descartada ao tentar entrar: no 401 a tela de login monta duas vezes (rota e recarga).
  const [error, setError] = useState(session.getRedirectMessage);
  const [successMessage, setSuccessMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const usernameValue = username.trim();
  const passwordValue = password.trim();
  const canSubmit = Boolean(usernameValue && passwordValue);

  useEffect(() => {
    const state = location.state as { successMessage?: string } | null;
    if (state?.successMessage) {
      session.clearRedirectMessage();
      setError("");
      setSuccessMessage(state.successMessage);
      navigate(location.pathname, { replace: true, state: null });
    }
  }, [location.pathname, location.state, navigate]);

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canSubmit) return;

    setLoading(true);
    session.clearRedirectMessage();
    setError("");
    setSuccessMessage("");
    try {
      const data = await loginPortal(usernameValue, passwordValue);
      login(data.token, data.usuario);
      navigate("/", { replace: true });
    } catch (requestError) {
      setError(getApiError(requestError, "Erro ao autenticar."));
      setLoading(false);
    }
  }

  return (
    <AuthLayout>
      <FeedbackToastBridge successMessage={successMessage} errorMessage={error} errorTitle="Falha no login" />
      <div className="auth-heading">
        <p className="eyebrow">Acesso</p>
        <h1>Entrar no portal</h1>
      </div>

      <form className="form-grid" onSubmit={handleSubmit}>
        <label className="field">
          <span>Login</span>
          <input
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            required
          />
        </label>
        <label className="field">
          <span>Senha</span>
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        {error ? (
          <p className="alert alert--danger" role="alert">
            {error}
          </p>
        ) : null}
        <div className="auth-actions">
          <button className="button" type="submit" disabled={loading || !canSubmit}>
            {loading ? "Entrando..." : "Entrar"}
          </button>
        </div>
        <Link className="text-link" to="/recuperar-senha">
          Esqueci a senha
        </Link>
      </form>
    </AuthLayout>
  );
}
