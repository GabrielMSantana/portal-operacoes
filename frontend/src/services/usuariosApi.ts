import { httpClient } from "./httpClient";

export type GrupoPortal = {
  id_grupo: number;
  nm_grupo: string;
};

export type UsuarioPermissao = {
  id_usuario: number;
  nm_login: string;
  nm_colaborador: string;
  nu_cpf_colaborador: string;
  nm_funcao: string;
  centro_custo: string;
  email?: string | null;
  status: string;
  grupos: string[];
};

export async function listarGrupos() {
  const { data } = await httpClient.get<GrupoPortal[]>("/gestao-usuarios/grupos");
  return data;
}

export async function listarUsuariosPermissoes() {
  const { data } = await httpClient.get<UsuarioPermissao[]>("/gestao-usuarios/usuarios/permissoes");
  return data;
}

export async function atualizarPermissoesUsuario(
  idUsuario: number,
  payload: { email_usuario: string; permissoes_usuario: string[] },
) {
  const { data } = await httpClient.put<{ status: string; mensagem: string }>(
    `/gestao-usuarios/usuarios/${idUsuario}/permissoes`,
    payload,
  );
  return data;
}
