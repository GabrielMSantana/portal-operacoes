import type { NavigationIcon, NavigationItem } from "@/lib/navigation";

export type SidebarEntry =
  | { type: "item"; item: NavigationItem }
  | { type: "group"; title: string; icon: NavigationIcon; items: NavigationItem[] };

/** Agrupa os itens por `sidebarGroup`, mantendo a ordem em que aparecem na navegação. */
export function buildSidebarEntries(items: NavigationItem[]) {
  const entries: SidebarEntry[] = [];
  const groups = new Map<string, Extract<SidebarEntry, { type: "group" }>>();

  for (const item of items) {
    if (!item.sidebar) continue;
    if (!item.sidebarGroup) {
      entries.push({ type: "item", item });
      continue;
    }

    const current = groups.get(item.sidebarGroup);
    if (current) {
      current.items.push(item);
      continue;
    }

    const group = { type: "group" as const, title: item.sidebarGroup, icon: item.icon, items: [item] };
    groups.set(group.title, group);
    entries.push(group);
  }

  return entries;
}
