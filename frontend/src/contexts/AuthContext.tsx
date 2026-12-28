import { ReactNode, createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { session } from "@/lib/session";
import { encerrarSessao, obterSessao, type Usuario } from "@/services/authApi";

type AuthContextType = {
  user: Usuario | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (token: string, user: Usuario) => void;
  updateUser: (patch: Partial<Usuario>) => void;
  logout: () => Promise<void>;
};

const FALHA_AO_VALIDAR = "Não foi possível validar a sessão. Entre novamente.";

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(session.hasStoredSession);

  useEffect(() => {
    if (!session.hasStoredSession()) return;

    async function bootstrap() {
      try {
        const data = await obterSessao();
        session.saveUser(data.usuario);
        setUser(data.usuario);
      } catch {
        // No 401 o cliente HTTP já limpou a sessão e deixou o aviso; aqui sobra a falha de rede ou do servidor.
        if (session.hasStoredSession()) session.setRedirectMessage(FALHA_AO_VALIDAR);
        session.clear();
        setUser(null);
      } finally {
        setLoading(false);
      }
    }

    void bootstrap();
  }, []);

  const login = useCallback((token: string, userData: Usuario) => {
    session.save(token, userData);
    setUser(userData);
  }, []);

  const updateUser = useCallback((patch: Partial<Usuario>) => {
    setUser((current) => {
      if (!current) return current;
      const next = { ...current, ...patch };
      session.saveUser(next);
      return next;
    });
  }, []);

  const logout = useCallback(async () => {
    try {
      await encerrarSessao();
    } catch {
      // a sessão local é limpa mesmo com falha remota
    } finally {
      session.clear();
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextType>(
    () => ({ user, loading, isAuthenticated: Boolean(user), login, updateUser, logout }),
    [user, loading, login, updateUser, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth deve ser usado dentro de AuthProvider.");
  }
  return context;
}
