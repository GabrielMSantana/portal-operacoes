import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import Modal from "@/components/modals/Modal";
import { normalizeText } from "@/lib/format";
import type { NavigationItem } from "@/lib/navigation";

export default function CommandSearch({ commands }: { commands: NavigationItem[] }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("@");

  function openSearch() {
    setQuery("@");
    setOpen(true);
  }

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        openSearch();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const filtered = useMemo(() => {
    // O "@" é só o convite para digitar: a busca vale para qualquer texto do comando.
    const term = normalizeText(query.trim().replace(/^@/, ""));
    return commands.filter((item) =>
      normalizeText([item.command, item.label, item.description, item.category, item.to].join(" ")).includes(term),
    );
  }, [commands, query]);

  function openFirst(event: FormEvent) {
    event.preventDefault();
    if (!filtered.length) return;
    setOpen(false);
    navigate(filtered[0].to);
  }

  return (
    <>
      <button className="command-trigger" type="button" onClick={openSearch}>
        <span className="command-trigger__icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
            <circle cx="11" cy="11" r="6" />
            <path d="m20 20-4.2-4.2" />
          </svg>
        </span>
        <span>Buscar comando</span>
        <kbd>Ctrl K</kbd>
      </button>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        eyebrow="Comandos"
        title="Central de comandos"
        description="Digite o atalho do módulo ou pesquise por nome, categoria ou rota."
      >
        <form className="command-search" onSubmit={openFirst}>
          <label className="field">
            <span>Pesquisar</span>
            <input
              autoFocus
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="@agenda, @perfil, @chamados"
            />
          </label>

          <div className="command-list">
            {filtered.length ? (
              filtered.map((item) => (
                <Link key={item.command} className="command-item" to={item.to} onClick={() => setOpen(false)}>
                  <div>
                    <strong>{item.label}</strong>
                    <p>{item.description}</p>
                  </div>
                  <div className="command-item__meta">
                    <span>{item.command}</span>
                    <small>{item.category}</small>
                  </div>
                </Link>
              ))
            ) : (
              <div className="empty-state">Nenhum comando encontrado para esse termo.</div>
            )}
          </div>
        </form>
      </Modal>
    </>
  );
}
