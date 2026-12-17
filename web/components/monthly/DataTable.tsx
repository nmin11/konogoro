import type { ReactNode } from "react";

/** A table of the report: the first column names the row, the rest are figures. */
export function DataTable({
  columns,
  rows,
}: {
  columns: string[];
  rows: { key: string; cells: ReactNode[] }[];
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[520px] border-collapse text-[15px]">
        <thead>
          <tr>
            {columns.map((column, index) => (
              <th
                key={column}
                scope="col"
                className={`border-b border-line px-3 py-2.5 font-mono text-xs font-normal text-muted ${index === 0 ? "text-left" : "text-right"}`}
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, cells }) => (
            <tr key={key}>
              <th
                scope="row"
                className="border-b border-line p-3 text-left font-medium"
              >
                {cells[0]}
              </th>
              {cells.slice(1).map((cell, index) => (
                <td
                  key={index}
                  className="border-b border-line p-3 text-right text-sm"
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
