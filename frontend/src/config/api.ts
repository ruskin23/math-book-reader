export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

/** Every backend path the app uses. Components never build URLs by hand. */
export const endpoints = {
  books: "/books",
  book: (id: number) => `/books/${id}`,
  bookToc: (id: number) => `/books/${id}/toc`,
  bookExtractions: (id: number) => `/books/${id}/extractions`,
  bookPdf: (id: number) => `/books/${id}/pdf`,
  extraction: (id: number) => `/extractions/${id}`,

  librarySummary: "/library/summary",
  libraryScan: "/library/scan",
  libraryProcess: "/library/process",
  libraryProcessBook: (id: number) => `/library/books/${id}/process`,

  experiments: "/experiments",
  experimentEmbed: (name: string) => `/experiments/${name}/embed`,
  experimentPromote: (name: string) => `/experiments/${name}/promote`,

  jobs: "/jobs",
  search: "/search",

  chatSessions: "/chat/sessions",
  chatSession: (id: string) => `/chat/sessions/${id}`,
  chatMessages: (id: string) => `/chat/sessions/${id}/messages`,
  chatStream: "/chat/stream",
} as const;
