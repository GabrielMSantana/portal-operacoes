import { useState } from "react";
import { NavLink, useLocation } from "react-router-dom";

import type { NavigationItem } from "@/lib/navigation";

import NavIcon from "./NavIcon";
import { buildSidebarEntries } from "./sidebarEntries";

type SidebarProps = {
  items: NavigationItem[];
  open: boolean;
  onNavigate: () => void;
};

export default function Sidebar({ items, open, onNavigate }: SidebarProps) {
  const { pathname } = useLocation();
  const [groupState, setGroupState] = useState<Record<string, boolean>>({});

  return (
    <aside className={`shell-sidebar${open ? " shell-sidebar--open" : ""}`} id="menu-principal">
      <nav className="shell-sidebar__nav" aria-label="Navegação principal">
        {buildSidebarEntries(items).map((entry) => {
          if (entry.type === "item") {
            return (
              <NavLink
                key={entry.item.to}
                to={entry.item.to}
                end
                onClick={onNavigate}
                className={({ isActive }) => `nav-item${isActive ? " nav-item--active" : ""}`}
              >
                <NavIcon icon={entry.item.icon} />
                <strong>{entry.item.label}</strong>
              </NavLink>
            );
          }

          // O grupo da página atual abre sozinho até o usuário decidir o contrário.
          const expanded = groupState[entry.title] ?? entry.items.some((item) => item.to === pathname);
          return (
            <div key={entry.title} className="nav-group">
              <button
                className={`nav-group__title${expanded ? " nav-group__title--open" : ""}`}
                type="button"
                onClick={() => setGroupState((current) => ({ ...current, [entry.title]: !expanded }))}
                aria-expanded={expanded}
              >
                <NavIcon icon={entry.icon} />
                <strong>{entry.title}</strong>
                <span className="nav-group__chevron" aria-hidden="true">
                  <span />
                  <span />
                </span>
              </button>
              {expanded ? (
                <div className="nav-group__items">
                  {entry.items.map((item) => (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end
                      onClick={onNavigate}
                      className={({ isActive }) => `nav-subitem${isActive ? " nav-subitem--active" : ""}`}
                    >
                      {item.label}
                    </NavLink>
                  ))}
                </div>
              ) : null}
            </div>
          );
        })}
      </nav>
    </aside>
  );
}
