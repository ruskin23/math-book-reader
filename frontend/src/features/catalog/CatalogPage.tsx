import { useMemo, useState } from "react";
import { useBooks, useLibrarySummary, useProcessPending, useScan } from "@/api/hooks";
import {
  Button,
  Card,
  EmptyState,
  Input,
  PageHeader,
  Select,
  Spinner,
  Stat,
} from "@/components/ui";
import { formatCount } from "@/lib/format";
import { BookTable } from "./BookTable";

const TOC_OPTIONS = [
  { value: "all", label: "All TOC states" },
  { value: "embedded", label: "Has TOC" },
  { value: "unmatched", label: "Unmatched" },
  { value: "none", label: "No TOC" },
  { value: "unknown", label: "Unknown" },
];

const STATUS_OPTIONS = [
  { value: "all", label: "All extraction states" },
  { value: "pending", label: "Pending" },
  { value: "processing", label: "Processing" },
  { value: "processed", label: "Processed" },
  { value: "failed", label: "Failed" },
];

export function CatalogPage() {
  const books = useBooks();
  const summary = useLibrarySummary();
  const scan = useScan();
  const processPending = useProcessPending();

  const [query, setQuery] = useState("");
  const [toc, setToc] = useState("all");
  const [status, setStatus] = useState("all");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (books.data ?? []).filter(
      (b) =>
        (toc === "all" || b.toc_status === toc) &&
        (status === "all" || b.segmentation_status === status) &&
        (!q || b.title.toLowerCase().includes(q) || b.file_name.toLowerCase().includes(q)),
    );
  }, [books.data, query, toc, status]);

  const tocCounts = summary.data?.toc ?? {};
  const segCounts = summary.data?.segmentation ?? {};
  const total = (books.data ?? []).length;
  const needAttention =
    (tocCounts.none ?? 0) + (tocCounts.unmatched ?? 0) + (segCounts.failed ?? 0);
  const indexed = (books.data ?? []).filter((b) => b.index_status === "processed").length;

  return (
    <>
      <PageHeader
        title="Catalog"
        subtitle="Every textbook in the library and how far extraction got."
        actions={
          <>
            <Button onClick={() => scan.mutate()} disabled={scan.isPending}>
              {scan.isPending && <Spinner />} Scan library
            </Button>
            <Button
              variant="primary"
              onClick={() => processPending.mutate()}
              disabled={processPending.isPending || (segCounts.pending ?? 0) === 0}
            >
              Process pending{segCounts.pending ? ` (${segCounts.pending})` : ""}
            </Button>
          </>
        }
      />

      <div className="space-y-4 p-6">
        <Card className="grid grid-cols-2 divide-x divide-line md:grid-cols-4">
          <Stat label="Books" value={formatCount(total)} />
          <Stat
            label="Usable TOC"
            value={formatCount(tocCounts.embedded ?? 0)}
            hint={
              total
                ? `${Math.round(((tocCounts.embedded ?? 0) / total) * 100)}% of library`
                : undefined
            }
          />
          <Stat
            label="Needs attention"
            value={formatCount(needAttention)}
            hint="no TOC, unmatched or failed"
          />
          <Stat
            label="Indexed"
            value={formatCount(indexed)}
            hint={
              summary.data?.live_experiment
                ? `live: ${summary.data.live_experiment}`
                : "no live experiment"
            }
          />
        </Card>

        <div className="flex flex-wrap items-center gap-2">
          <Input
            className="w-64"
            placeholder="Filter by title or file name"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Select ariaLabel="TOC state" value={toc} onValueChange={setToc} options={TOC_OPTIONS} />
          <Select
            ariaLabel="Extraction state"
            value={status}
            onValueChange={setStatus}
            options={STATUS_OPTIONS}
          />
          <span className="ml-auto text-xs text-muted">
            {filtered.length} of {total}
          </span>
        </div>

        <Card className="overflow-hidden">
          {books.isLoading ? (
            <div className="flex justify-center py-16">
              <Spinner />
            </div>
          ) : total === 0 ? (
            <EmptyState
              title="The library is empty"
              hint="Put PDFs in the blob folder (data/blobs) and press Scan library."
            />
          ) : filtered.length === 0 ? (
            <EmptyState title="No books match these filters" />
          ) : (
            <BookTable books={filtered} />
          )}
        </Card>
      </div>
    </>
  );
}
