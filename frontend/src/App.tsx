import { Suspense, lazy } from "react";
import { Outlet, Route, Routes } from "react-router-dom";

import AppShell from "@/components/layout/AppShell";
import ProtectedRoute from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/contexts/AuthContext";
import { ToastProvider } from "@/contexts/ToastContext";
import LoginPage from "@/features/auth/LoginPage";
import RecuperarSenhaPage from "@/features/auth/RecuperarSenhaPage";
import HomePage from "@/features/home/HomePage";
import NotFoundPage from "@/features/home/NotFoundPage";
import { GROUPS } from "@/lib/permissions";

const PerfilPage = lazy(() => import("@/features/perfil/PerfilPage"));
const PermissoesPage = lazy(() => import("@/features/permissoes/PermissoesPage"));
const ArquivosImportacaoPage = lazy(() => import("@/features/arquivos/ArquivosImportacaoPage"));
const ArquivosExportacaoPage = lazy(() => import("@/features/arquivos/ArquivosExportacaoPage"));
const ChamadosPage = lazy(() => import("@/features/chamados/ChamadosPage"));
const AgendaPage = lazy(() => import("@/features/agenda/AgendaPage"));
const EmailsPage = lazy(() => import("@/features/emails/EmailsPage"));

function GroupRoute({ groups }: { groups?: string[] }) {
  return (
    <ProtectedRoute allowedGroups={groups}>
      <Suspense
        fallback={
          <div className="page-loader" role="status">
            Carregando página...
          </div>
        }
      >
        <Outlet />
      </Suspense>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/recuperar-senha" element={<RecuperarSenhaPage />} />

          <Route
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route element={<GroupRoute />}>
              <Route index element={<HomePage />} />
              <Route path="/perfil" element={<PerfilPage />} />
            </Route>
            <Route element={<GroupRoute groups={GROUPS.admin} />}>
              <Route path="/permissoes" element={<PermissoesPage />} />
            </Route>
            <Route element={<GroupRoute groups={GROUPS.arquivos} />}>
              <Route path="/arquivos/importacao" element={<ArquivosImportacaoPage />} />
              <Route path="/arquivos/exportacao" element={<ArquivosExportacaoPage />} />
            </Route>
            <Route element={<GroupRoute groups={GROUPS.chamados} />}>
              <Route path="/chamados" element={<ChamadosPage />} />
            </Route>
            <Route element={<GroupRoute groups={GROUPS.agenda} />}>
              <Route path="/agenda" element={<AgendaPage />} />
            </Route>
            <Route element={<GroupRoute groups={GROUPS.emailDashboard} />}>
              <Route path="/emails" element={<EmailsPage />} />
            </Route>
          </Route>

          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </AuthProvider>
    </ToastProvider>
  );
}
