import { useState } from "react";
import { Link } from "react-router";
import { useBooks, useSearch } from "@/api/hooks";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  PageHeader,
  Select,
  Spinner,
  ToggleChip,
} from "@/components/ui";
import { routes } from "@/config/routes";
import { formatPages } from "@/lib/format";

const LEVELS = [1, 2, 3];
const LEVEL_NAME: Record<number, string> = { 1: "chapter", 2: "section", 3: "subsection" };

export function SearchPage() {
  const books = useBooks();
  const search = useSearch();
  const [query, setQuery] = useState("");
  const [bookId, setBookId] = useState("all");
  const [levels, setLevels] = useState<number[]>([]);

  const indexed = (books.data ?? []).filter((b) => b.index_status === "processed");
  const bookOptions = [
    { value: "all", label: "All indexed books" },
    ...indexed.map((b) => ({ value: String(b.id), label: b.title })),
  ];

  const submit = () => {
    if (!query.trim()) return;
    search.mutate({
      query,
      k: 10,
      book_ids: bookId === "all" ? null : [Number(bookId)],
      levels: levels.length ? levels : null,
    });
  };

  const toggleLevel = (level: number, on: boolean) =>
    setLevels((cur) => (on ? [...cur, level] : cur.filter((l) => l !== level)));

  return (
    <>
      <PageHeader
        title="Search"
        subtitle="Semantic search over heading and text, with metadata filters."
      />
      <div className="mx-auto max-w-3xl space-y-4 p-6">
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          <div className="flex gap-2">
            <Input
              className="flex-1"
              placeholder="e.g. what makes a subgroup normal"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              autoFocus
            />
            <Button variant="primary" type="submit" disabled={search.isPending}>
              {search.isPending && <Spinner />} Search
            </Button>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Select
              ariaLabel="Book"
              value={bookId}
              onValueChange={setBookId}
              options={bookOptions}
              className="max-w-64"
            />
            <span className="ml-2 text-xs text-muted">Heading level</span>
            {LEVELS.map((level) => (
              <ToggleChip
                key={level}
                pressed={levels.includes(level)}
                onPressedChange={(on) => toggleLevel(level, on)}
              >
                {level} · {LEVEL_NAME[level]}
              </ToggleChip>
            ))}
          </div>
        </form>

        {search.error && <p className="text-sm text-bad">{search.error.message}</p>}

        {search.data?.length === 0 && <EmptyState title="No results" />}
        <ol className="space-y-3">
          {search.data?.map((hit) => (
            <li key={hit.chunk_id}>
              <Card className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <Link
                      to={routes.book(hit.book_id, hit.extraction_id)}
                      className="font-serif text-lg leading-snug hover:text-accent"
                    >
                      {hit.heading}
                    </Link>
                    <p className="mt-0.5 truncate text-xs text-muted">
                      {hit.book_title} · {hit.heading_path} ·{" "}
                      {formatPages(hit.page_start, hit.page_end)}
                    </p>
                  </div>
                  <Badge tone="info">{hit.score.toFixed(3)}</Badge>
                </div>
                <p className="mt-2 line-clamp-4 text-sm text-muted">
                  {hit.text.slice(hit.heading_path.length).trim()}
                </p>
              </Card>
            </li>
          ))}
        </ol>
      </div>
    </>
  );
}
