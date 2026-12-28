import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import type { NavigationItem } from "@/lib/navigation";
import type { Usuario } from "@/services/authApi";

import NavIcon from "./NavIcon";

type UserMenuProps = {
  user: Usuario | null;
  items: NavigationItem[];
  onLogout: () => void;
};

export default function UserMenu({ user, items, onLogout }: UserMenuProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;

    function handleClickOutside(event: MouseEvent) {
      if (!containerRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }

    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div className="user-menu" ref={containerRef}>
      <button
        className={`user-menu__trigger${open ? " user-menu__trigger--open" : ""}`}
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
      >
        <span className="user-menu__identity">
          <strong>{user?.nm_colaborador || "Usuário"}</strong>
          <small>{user?.nm_login || "-"}</small>
        </span>
        <span className="user-menu__chevron" aria-hidden="true">
          <span />
          <span />
        </span>
      </button>

      {open ? (
        <div className="user-menu__dropdown">
          {items.map((item) => (
            <Link key={item.to} className="user-menu__item" to={item.to} onClick={() => setOpen(false)}>
              <NavIcon icon={item.icon} />
              <span>{item.label}</span>
            </Link>
          ))}
          <button className="user-menu__item user-menu__item--danger" type="button" onClick={onLogout}>
            <NavIcon icon="logout" />
            <span>Sair</span>
          </button>
        </div>
      ) : null}
    </div>
  );
}
