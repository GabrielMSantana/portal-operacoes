import { ReactNode, useEffect, useState } from "react";

import { downloadCsv } from "@/lib/csv";

export type Column<T> = {
  id: string;
  title: string;
  accessor: (row: T) => unknown;
  render?: (row: T) => ReactNode;
  sortable?: boolean;
  align?: "left" | "center" | "right";
  /** Colunas só com botões ficam fora do CSV. */
  exportable?: boolean;
};

type DataTableProps<T> = {
  columns: Column<T>[];
  data: T[];
  rowKey: (row: T) => string | number;
  title?: string;
  className?: string;
  searchPlaceholder?: string;
  pageSize?: number;
  exportFileName?: string;
  initialSortColumn?: string;
  initialSortDirection?: "asc" | "desc";
  emptyMessage?: string;
};

export default function DataTable<T>({
  columns,
  data,
  rowKey,
  title,
  className,
  searchPlaceholder = "Buscar na tabela",
  pageSize = 8,
  exportFileName = "export.csv",
  initialSortColumn,
  initialSortDirection = "desc",
  emptyMessage = "Nenhum registro encontrado.",
}: DataTableProps<T>) {
  const [search, setSearch] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [sortColumn, setSortColumn] = useState(
    initialSortColumn ?? columns.find((column) => column.sortable)?.id ?? columns[0]?.id ?? "",
  );
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">(initialSortDirection);

  const normalizedSearch = search.trim().toLowerCase();
  const filtered = data.filter((row) =>
    !normalizedSearch ||
    columns.some((column) => String(column.accessor(row) ?? "").toLowerCase().includes(normalizedSearch)),
  );

  const sorted = [...filtered].sort((left, right) => {
    const column = columns.find((item) => item.id === sortColumn);
    if (!column) return 0;

    const leftValue = column.accessor(left);
    const rightValue = column.accessor(right);

    if (typeof leftValue === "number" && typeof rightValue === "number") {
      return sortDirection === "asc" ? leftValue - rightValue : rightValue - leftValue;
    }

    const comparison = String(leftValue ?? "").localeCompare(String(rightValue ?? ""), "pt-BR", {
      numeric: true,
      sensitivity: "base",
    });
    return sortDirection === "asc" ? comparison : -comparison;
  });

  const totalPages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const page = Math.min(currentPage, totalPages);
  const paginated = sorted.slice((page - 1) * pageSize, page * pageSize);

  useEffect(() => {
    setCurrentPage(1);
  }, [search, data.length]);

  function handleSort(columnId: string) {
    if (sortColumn === columnId) {
      setSortDirection(sortDirection === "asc" ? "desc" : "asc");
      return;
    }

    setSortColumn(columnId);
    setSortDirection("desc");
  }

  function exportCsv() {
    const exported = columns.filter((column) => column.exportable !== false);
    downloadCsv(
      exportFileName,
      exported.map((column) => column.title),
      sorted.map((row) => exported.map((column) => column.accessor(row))),
    );
  }

  function ariaSort(columnId: string) {
    if (columnId !== sortColumn) return undefined;
    return sortDirection === "asc" ? "ascending" : "descending";
  }

  return (
    <div className={`data-table${className ? ` ${className}` : ""}`}>
      <div className="data-table__toolbar">
        <div className="data-table__toolbar-meta">
          {title ? <h3>{title}</h3> : null}
          <span className="data-table__record-count">{sorted.length === 1 ? "1 registro" : `${sorted.length} registros`}</span>
        </div>

        <div className="data-table__toolbar-actions">
          <input
            className="data-table__search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder={searchPlaceholder}
            aria-label={searchPlaceholder}
          />
          <button className="button button--secondary" type="button" onClick={exportCsv} disabled={!sorted.length}>
            Exportar CSV
          </button>
        </div>
      </div>

      <div className="table-shell">
        <table className="table">
          <thead>
            <tr>
              {columns.map((column) => (
                <th
                  key={column.id}
                  className={column.align === "right" ? "table__cell--right" : ""}
                  aria-sort={column.sortable ? ariaSort(column.id) : undefined}
                >
                  {column.sortable ? (
                    <button
                      className={`table__sort table__sort--enabled${column.align === "right" ? " table__sort--right" : ""}`}
                      type="button"
                      onClick={() => handleSort(column.id)}
                    >
                      {column.title}
                    </button>
                  ) : (
                    column.title
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paginated.length ? (
              paginated.map((row) => (
                <tr key={rowKey(row)}>
                  {columns.map((column) => (
                    <td
                      key={column.id}
                      className={column.align === "right" ? "table__cell--right" : column.align === "center" ? "table__cell--center" : ""}
                    >
                      {column.render ? column.render(row) : String(column.accessor(row) ?? "-")}
                    </td>
                  ))}
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={columns.length}>
                  <div className="empty-state empty-state--inline">{emptyMessage}</div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="data-table__footer">
        <span>
          Página {page} de {totalPages}
        </span>
        <div className="data-table__pagination">
          <button className="button button--ghost-neutral" type="button" disabled={page <= 1} onClick={() => setCurrentPage(page - 1)}>
            Anterior
          </button>
          <button
            className="button button--ghost-neutral"
            type="button"
            disabled={page >= totalPages}
            onClick={() => setCurrentPage(page + 1)}
          >
            Próxima
          </button>
        </div>
      </div>
    </div>
  );
}
