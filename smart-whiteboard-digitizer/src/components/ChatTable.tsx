import React from 'react';
import { Formula } from '../lib/chatMarkdown';

export interface TableSpec {
  kind: 'table';
  title: string;
  subtitle?: string;
  columns: string[];
  // Hàng có 1 ô là nội dung chung, trải ngang mọi cột. Hàng math chứa danh sách công thức LaTeX.
  rows: { label: string; math?: boolean; cells: (string | string[])[] }[];
}

const stripDelimiters = (tex: string) => tex.trim().replace(/^(\$\$?|\\\(|\\\[)|(\$\$?|\\\)|\\\])$/g, '');

export function ChatTable({ table }: { table: TableSpec; key?: React.Key }) {
  return (
    <figure className="mt-3 rounded-xl border border-[#E5E7EB] bg-white overflow-hidden">
      <figcaption className="px-3 pt-3 pb-2">
        <div className="text-[12px] font-semibold text-[#111827] break-words">{table.title}</div>
        {table.subtitle && <div className="text-[11px] text-[#6B7280]">{table.subtitle}</div>}
      </figcaption>
      <table className="w-full table-fixed text-[11px] border-t border-[#E5E7EB]">
        <thead>
          <tr className="bg-[#F9FAFB]">
            <th className="w-[24%] p-2" />
            {table.columns.map((c, i) => (
              <th key={i} scope="col" className="p-2 text-left align-top font-semibold text-[#111827] break-words">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map(row => (
            <tr key={row.label} className="border-t border-[#E5E7EB] align-top">
              <th scope="row" className="p-2 text-left font-medium text-[#6B7280]">{row.label}</th>
              {row.cells.map((cell, i) => (
                <td key={i} colSpan={row.cells.length === 1 ? table.columns.length : 1}
                    className="p-2 text-[#374151] break-words">
                  {row.math && Array.isArray(cell)
                    ? cell.length === 0 ? '—' : cell.map((f, j) => (
                      <div key={j} className="max-w-full overflow-x-auto overflow-y-hidden py-0.5">
                        <Formula tex={stripDelimiters(f)} />
                      </div>
                    ))
                    : cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
