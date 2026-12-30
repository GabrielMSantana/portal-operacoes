import type { ReactNode } from "react";

import DataTable, { type Column } from "@/components/tables/DataTable";
import { formatBytes } from "@/lib/format";
import type { ItemCompartilhado } from "@/services/arquivosApi";

import type { NavegadorArquivos } from "./useNavegadorArquivos";

type ItensTableProps = {
  navegador: NavegadorArquivos;
  title: string;
  exportFileName: string;
  renderAcaoArquivo?: (item: ItemCompartilhado) => ReactNode;
};

export default function ItensTable({ navegador, title, exportFileName, renderAcaoArquivo }: ItensTableProps) {
  const { itens, consultado, carregando, caminhoOcupado, abrir, copiarCaminho } = navegador;

  const columns: Column<ItemCompartilhado>[] = [
    {
      id: "nome",
      title: "Nome",
      accessor: (row) => row.nome,
      sortable: true,
      render: (row) => (
        <span className="arquivos-table__name" title={row.nome}>
          {row.nome}
        </span>
      ),
    },
    {
      id: "tamanho",
      title: "Tamanho",
      accessor: (row) => row.tamanho_bytes ?? -1,
      sortable: true,
      render: (row) => (row.tipo === "arquivo" ? formatBytes(row.tamanho_bytes ?? 0) : "-"),
    },
    { id: "data", title: "Atualização", accessor: (row) => row.data_modificacao || "-", sortable: true },
    {
      id: "acoes",
      title: "Ação",
      accessor: (row) => row.caminho,
      align: "right",
      render: (row) => (
        <div className="table-actions">
          {row.tipo === "pasta" ? (
            <button
              className="button button--secondary"
              type="button"
              disabled={carregando}
              aria-label={`Abrir pasta ${row.nome}`}
              onClick={() => void abrir(row)}
            >
              {caminhoOcupado === row.caminho ? "Abrindo..." : "Abrir pasta"}
            </button>
          ) : (
            renderAcaoArquivo?.(row)
          )}
          <button
            className="button button--ghost-neutral"
            type="button"
            aria-label={`Copiar caminho de ${row.nome}`}
            onClick={() => void copiarCaminho(row)}
          >
            Copiar caminho
          </button>
        </div>
      ),
    },
  ];

  return (
    <DataTable
      className="arquivos-table"
      title={`${title}${consultado ? ` - ${consultado}` : ""}`}
      exportFileName={exportFileName}
      pageSize={12}
      searchPlaceholder="Buscar por nome ou caminho"
      initialSortDirection="asc"
      emptyMessage={consultado ? "Esta pasta está vazia." : "Informe um caminho para listar o conteúdo."}
      data={itens}
      rowKey={(row) => row.caminho}
      columns={columns}
    />
  );
}
