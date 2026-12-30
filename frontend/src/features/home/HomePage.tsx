import { Link } from "react-router-dom";

import PageHeader from "@/components/ui/PageHeader";
import { useAuth } from "@/contexts/AuthContext";
import { APP_DESCRIPTION, APP_NAME, navigationItems } from "@/lib/navigation";
import { hasRouteAccess } from "@/lib/permissions";

export default function HomePage() {
  const { user } = useAuth();
  const modules = navigationItems.filter(
    (item) => item.sidebar && item.to !== "/" && hasRouteAccess(user?.grupos ?? [], item.groups),
  );

  return (
    <div className="stack-md">
      <PageHeader eyebrow="Painel operacional" title={APP_NAME} description={APP_DESCRIPTION} />

      {modules.length ? (
        <section className="home-grid" aria-label="Módulos disponíveis">
          {modules.map((item) => (
            <Link key={item.to} className="module-card module-card--compact" to={item.to}>
              <span className="module-card__eyebrow">{item.category}</span>
              <strong>{item.label}</strong>
              <p>{item.description}</p>
            </Link>
          ))}
        </section>
      ) : (
        <div className="empty-state">
          Nenhum módulo liberado para o seu perfil. Fale com um administrador para ajustar os grupos de acesso.
        </div>
      )}
    </div>
  );
}
