import { describe, expect, it } from "vitest";

import { GROUPS, hasRouteAccess } from "./permissions";

describe("hasRouteAccess", () => {
  it("libera rotas sem grupos para qualquer usuário autenticado", () => {
    expect(hasRouteAccess([])).toBe(true);
    expect(hasRouteAccess([], [])).toBe(true);
  });

  it("exige ao menos um dos grupos da rota", () => {
    expect(hasRouteAccess(["RH", "GERENCIA"], GROUPS.agenda)).toBe(true);
    expect(hasRouteAccess(["RH"], GROUPS.agenda)).toBe(false);
    expect(hasRouteAccess([], GROUPS.admin)).toBe(false);
  });

  it("dá aos administradores acesso a todos os módulos", () => {
    Object.values(GROUPS).forEach((grupos) => expect(hasRouteAccess(["DESENVOLVIMENTO"], grupos)).toBe(true));
  });
});
