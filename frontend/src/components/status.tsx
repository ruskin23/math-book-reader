import type { Book, SegmentationStatus, TocStatus } from "@/api/types";
import { Badge, Progress, Tooltip } from "@/components/ui";
import type { Tone } from "@/components/ui";

const TOC_LABEL: Record<TocStatus, { label: string; tone: Tone; hint: string }> = {
  embedded: { label: "TOC", tone: "ok", hint: "The PDF has an embedded table of contents." },
  unmatched: {
    label: "Unmatched",
    tone: "warn",
    hint: "The PDF has a TOC but no heading could be located in the text.",
  },
  none: { label: "No TOC", tone: "bad", hint: "The PDF has no embedded table of contents." },
  unknown: { label: "Unknown", tone: "neutral", hint: "Not processed yet." },
};

export function TocBadge({ status }: { status: TocStatus }) {
  const { label, tone, hint } = TOC_LABEL[status];
  return (
    <Tooltip content={hint}>
      <span>
        <Badge tone={tone}>{label}</Badge>
      </span>
    </Tooltip>
  );
}

const SEGMENTATION_TONE: Record<SegmentationStatus, Tone> = {
  pending: "neutral",
  processing: "info",
  processed: "ok",
  failed: "bad",
};

export function SegmentationBadge({
  book,
}: {
  book: Pick<Book, "segmentation_status" | "segmentation_error">;
}) {
  const badge = (
    <span>
      <Badge tone={SEGMENTATION_TONE[book.segmentation_status]}>{book.segmentation_status}</Badge>
    </span>
  );
  return book.segmentation_error ? (
    <Tooltip content={book.segmentation_error}>{badge}</Tooltip>
  ) : (
    badge
  );
}

export function IndexBadge({ status }: { status: Book["index_status"] }) {
  if (!status) return <Badge>not indexed</Badge>;
  const tone: Tone = status === "processed" ? "ok" : status === "failed" ? "bad" : "info";
  return <Badge tone={tone}>{status === "processed" ? "indexed" : status}</Badge>;
}

export function Coverage({ located, total }: { located: number; total: number }) {
  if (total === 0) return <span className="text-muted">—</span>;
  const ratio = located / total;
  const tone = ratio >= 0.95 ? "ok" : ratio >= 0.7 ? "warn" : "bad";
  return (
    <Tooltip content={`${located} of ${total} TOC headings were located in the text`}>
      <div className="flex w-32 items-center gap-2">
        <Progress value={located} max={total} tone={tone} />
        <span className="w-14 shrink-0 text-right text-xs tabular-nums text-muted">
          {located}/{total}
        </span>
      </div>
    </Tooltip>
  );
}
