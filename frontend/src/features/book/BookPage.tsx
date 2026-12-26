import { useMemo } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { useBook, useExtraction, useToc } from "@/api/hooks";
import { endpoints } from "@/config/api";
import { apiUrl } from "@/api/client";
import type { TocNode } from "@/api/types";
import { Coverage, IndexBadge, SegmentationBadge, TocBadge } from "@/components/status";
import { Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { routes } from "@/config/routes";
import { formatPages } from "@/lib/format";
import { TocTree } from "./TocTree";

export function BookPage() {
  const bookId = Number(useParams().id);
  const [params, setParams] = useSearchParams();
  const extractionParam = params.get("extraction");
  const selectedExtractionId = extractionParam ? Number(extractionParam) : null;

  const book = useBook(bookId);
  const toc = useToc(bookId);
  const extraction = useExtraction(selectedExtractionId);

  const selectedTocId = useMemo(
    () => toc.data?.find((n) => n.extraction_id === selectedExtractionId)?.id ?? null,
    [toc.data, selectedExtractionId],
  );

  const select = (node: TocNode) => {
    if (node.extraction_id !== null) setParams({ extraction: String(node.extraction_id) });
  };

  if (book.isLoading) {
    return (
      <div className="flex justify-center py-24">
        <Spinner />
      </div>
    );
  }
  if (!book.data) return <EmptyState title="Book not found" />;
  const b = book.data;

  const pdfPage = extraction.data?.page_start ?? 1;

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title={b.title}
        subtitle={
          <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <Link to={routes.catalog} className="hover:text-ink">
              ← Catalog
            </Link>
            <span>{b.total_pages ?? "?"} pages</span>
            <TocBadge status={b.toc_status} />
            <Coverage located={b.headings_located} total={b.toc_entry_count} />
            <SegmentationBadge book={b} />
            <IndexBadge status={b.index_status} />
          </span>
        }
      />

      {b.segmentation_error && (
        <p className="border-b border-line bg-bad-bg px-6 py-2 text-sm text-bad">
          {b.segmentation_error}
        </p>
      )}

      {b.toc_status === "none" ? (
        <EmptyState
          title="This PDF has no table of contents"
          hint="Without one there are no headings to split the text on."
        />
      ) : (
        <div className="grid min-h-0 flex-1 grid-cols-[300px_minmax(0,1fr)_minmax(0,1fr)] gap-3 p-3">
          <Card className="overflow-auto">
            {toc.isLoading ? (
              <div className="flex justify-center py-8">
                <Spinner />
              </div>
            ) : (
              <TocTree nodes={toc.data ?? []} selectedId={selectedTocId} onSelect={select} />
            )}
          </Card>

          <Card className="overflow-auto">
            {extraction.data ? (
              <article className="p-5">
                <p className="text-xs text-muted">{extraction.data.heading_path}</p>
                <h2 className="mt-1 font-serif text-xl">{extraction.data.heading}</h2>
                <p className="mt-1 text-xs text-muted">
                  level {extraction.data.level} ·{" "}
                  {formatPages(extraction.data.page_start, extraction.data.page_end)} ·{" "}
                  {extraction.data.content.length.toLocaleString()} characters
                </p>
                <pre className="mt-4 whitespace-pre-wrap font-serif text-[15px] leading-relaxed">
                  {extraction.data.content}
                </pre>
              </article>
            ) : (
              <EmptyState
                title="Select a heading"
                hint="Headings marked missing could not be located in the text."
              />
            )}
          </Card>

          <Card className="overflow-hidden">
            <iframe
              key={pdfPage}
              title="Source PDF"
              className="h-full w-full"
              src={`${apiUrl(endpoints.bookPdf(bookId))}#page=${pdfPage}`}
            />
          </Card>
        </div>
      )}
    </div>
  );
}
