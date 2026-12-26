export const routes = {
  catalog: "/",
  book: (id: number, extractionId?: number) =>
    extractionId === undefined ? `/books/${id}` : `/books/${id}?extraction=${extractionId}`,
  search: "/search",
  chat: "/chat",
  index: "/index",
} as const;
