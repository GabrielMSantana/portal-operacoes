import { useEffect, useState } from "react";
import { Link, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "@/contexts/AuthContext";
import { navigationItems } from "@/lib/navigation";
import { hasRouteAccess } from "@/lib/permissions";

import AppFooter from "./AppFooter";
import BrandMark from "./BrandMark";
import CommandSearch from "./CommandSearch";
import Sidebar from "./Sidebar";
import UserMenu from "./UserMenu";
import { clearSessionAlerts } from "./shellAlerts";
import { useShellAlerts } from "./useShellAlerts";

export default function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { alert, dismiss } = useShellAlerts(user);
  const items = navigationItems.filter((item) => hasRouteAccess(user?.grupos ?? [], item.groups));

  useEffect(() => {
    if (!sidebarOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSidebarOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [sidebarOpen]);

  async function handleLogout() {
    await logout();
    if (user) clearSessionAlerts(user.nm_login);
    navigate("/login", { replace: true });
  }

  function handleOpenAlert() {
    if (!alert) return;
    navigate(alert.route, {
      state: alert.chamadoId ? { focusChamadoId: alert.chamadoId, openDetail: true } : undefined,
    });
    dismiss();
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#conteudo">
        Ir para o conteúdo
      </a>
      <header className="shell-header">
        <div className="shell-header__brand">
          <button
            className="icon-button shell-header__menu"
            type="button"
            onClick={() => setSidebarOpen((value) => !value)}
            aria-label={sidebarOpen ? "Fechar menu" : "Abrir menu"}
            aria-expanded={sidebarOpen}
            aria-controls="menu-principal"
          >
            <span className="menu-bars" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
          </button>
          <Link to="/" className="brand">
            <BrandMark />
          </Link>
        </div>

        <div className="shell-header__center">
          <CommandSearch commands={items} />
        </div>

        <div className="shell-header__actions">
          <UserMenu user={user} items={items.filter((item) => item.userMenu)} onLogout={() => void handleLogout()} />
        </div>
      </header>

      <Sidebar items={items} open={sidebarOpen} onNavigate={() => setSidebarOpen(false)} />

      {sidebarOpen ? (
        <button
          className="shell-backdrop"
          type="button"
          aria-label="Fechar menu"
          onClick={() => setSidebarOpen(false)}
        />
      ) : null}

      <div className="shell-main">
        <div className="shell-main__body">
          <main className="page-content" id="conteudo" tabIndex={-1}>
            <Outlet />
          </main>
        </div>
        <AppFooter />
      </div>

      {alert ? (
        <div className="shell-alert" role="status" key={alert.id}>
          <div className="shell-alert__content">
            <strong>{alert.title}</strong>
            <p>{alert.message}</p>
          </div>
          <div className="shell-alert__actions">
            <button className="button" type="button" onClick={handleOpenAlert}>
              Conferir agora
            </button>
            <button className="shell-alert__close" type="button" onClick={dismiss} aria-label="Fechar aviso">
              ×
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
