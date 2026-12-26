import {
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  type SortingState,
  useReactTable,
} from "@tanstack/react-table";
import { useState } from "react";
import { useNavigate } from "react-router";
import { useProcessBook } from "@/api/hooks";
import type { Book } from "@/api/types";
import { Coverage, IndexBadge, SegmentationBadge, TocBadge } from "@/components/status";
import { Button } from "@/components/ui";
import { cn } from "@/lib/cn";
import { routes } from "@/config/routes";
import { formatBytes } from "@/lib/format";

export function BookTable({ books }: { books: Book[] }) {
  const navigate = useNavigate();
  const processBook = useProcessBook();
  const [sorting, setSorting] = useState<SortingState>([{ id: "title", desc: false }]);

  const columns: ColumnDef<Book>[] = [
    {
      id: "title",
      header: "Title",
      accessorFn: (b) => b.title,
      cell: ({ row }) => (
        <div className="min-w-0">
          <div className="truncate font-medium">{row.original.title}</div>
          <div className="truncate text-xs text-muted">
            {row.original.file_name} · {formatBytes(row.original.file_size)}
          </div>
        </div>
      ),
    },
    {
      id: "pages",
      header: "Pages",
      accessorFn: (b) => b.total_pages ?? 0,
      cell: ({ row }) => <span className="tabular-nums">{row.original.total_pages ?? "—"}</span>,
    },
    {
      id: "toc",
      header: "TOC",
      accessorFn: (b) => b.toc_status,
      cell: ({ row }) => <TocBadge status={row.original.toc_status} />,
    },
    {
      id: "coverage",
      header: "Headings located",
      accessorFn: (b) => (b.toc_entry_count ? b.headings_located / b.toc_entry_count : -1),
      cell: ({ row }) => (
        <Coverage located={row.original.headings_located} total={row.original.toc_entry_count} />
      ),
    },
    {
      id: "extraction",
      header: "Extraction",
      accessorFn: (b) => b.segmentation_status,
      cell: ({ row }) => <SegmentationBadge book={row.original} />,
    },
    {
      id: "index",
      header: "Index",
      accessorFn: (b) => b.index_status ?? "",
      cell: ({ row }) => <IndexBadge status={row.original.index_status} />,
    },
    {
      id: "actions",
      header: "",
      enableSorting: false,
      cell: ({ row }) => (
        <Button
          size="sm"
          variant="ghost"
          disabled={row.original.segmentation_status === "processing" || processBook.isPending}
          onClick={(e) => {
            e.stopPropagation();
            processBook.mutate(row.original.id);
          }}
        >
          Reprocess
        </Button>
      ),
    },
  ];

  // TanStack Table returns unmemoizable functions; React Compiler skips this component, which is fine.
  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data: books,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <table className="w-full table-fixed text-sm">
      <colgroup>
        <col />
        <col className="w-20" />
        <col className="w-28" />
        <col className="w-44" />
        <col className="w-28" />
        <col className="w-28" />
        <col className="w-28" />
      </colgroup>
      <thead className="border-b border-line bg-sunken/50 text-left">
        {table.getHeaderGroups().map((group) => (
          <tr key={group.id}>
            {group.headers.map((header) => {
              const sorted = header.column.getIsSorted();
              return (
                <th
                  key={header.id}
                  className={cn(
                    "px-4 py-2 text-[11px] font-medium uppercase tracking-wider text-muted",
                    header.column.getCanSort() && "cursor-pointer select-none hover:text-ink",
                  )}
                  onClick={header.column.getToggleSortingHandler()}
                >
                  {flexRender(header.column.columnDef.header, header.getContext())}
                  {sorted === "asc" ? " ↑" : sorted === "desc" ? " ↓" : ""}
                </th>
              );
            })}
          </tr>
        ))}
      </thead>
      <tbody>
        {table.getRowModel().rows.map((row) => (
          <tr
            key={row.id}
            tabIndex={0}
            onClick={() => navigate(routes.book(row.original.id))}
            onKeyDown={(e) => e.key === "Enter" && navigate(routes.book(row.original.id))}
            className="cursor-pointer border-b border-line last:border-0 hover:bg-sunken/60"
          >
            {row.getVisibleCells().map((cell) => (
              <td key={cell.id} className="px-4 py-2.5 align-middle">
                {flexRender(cell.column.columnDef.cell, cell.getContext())}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
