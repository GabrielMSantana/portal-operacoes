import type { ReactNode } from "react";

import AppFooter from "@/components/layout/AppFooter";
import BrandMark from "@/components/layout/BrandMark";
import { APP_DESCRIPTION } from "@/lib/navigation";

const DESTAQUES = ["Chamados com histórico e evidências", "Agenda de visitas com ata e pendências", "Troca de arquivos com auditoria", "Indicadores de e-mail por carteira"];

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="auth-shell">
      <aside className="auth-panel auth-panel--hero">
        <BrandMark size="lg" />
        <div className="auth-hero__content">
          <p>{APP_DESCRIPTION}</p>
          <ul>
            {DESTAQUES.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </aside>
      <main className="auth-panel auth-panel--centered">
        <div className="auth-panel__content">{children}</div>
      </main>
      <AppFooter />
    </div>
  );
}
