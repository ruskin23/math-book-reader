import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/config/api";
import { del, get, post } from "./client";
import type {
  Book,
  ChatMessage,
  ChatSession,
  Experiment,
  ExtractionRow,
  ExtractionSummary,
  Job,
  LibrarySummary,
  SearchHit,
  TocNode,
} from "./types";

const POLL_MS = 1500;

export function useJobs() {
  return useQuery({
    queryKey: ["jobs"],
    queryFn: () => get<Job[]>(endpoints.jobs),
    refetchInterval: (q) => (q.state.data?.some((j) => j.status === "running") ? POLL_MS : false),
  });
}

function useHasRunningJob(): boolean {
  const { data } = useJobs();
  return data?.some((j) => j.status === "running") ?? false;
}

export function useBooks() {
  const running = useHasRunningJob();
  return useQuery({
    queryKey: ["books"],
    queryFn: () => get<Book[]>(endpoints.books),
    refetchInterval: running ? POLL_MS : false,
  });
}

export function useBook(id: number) {
  return useQuery({ queryKey: ["books", id], queryFn: () => get<Book>(endpoints.book(id)) });
}

export function useToc(bookId: number) {
  return useQuery({
    queryKey: ["books", bookId, "toc"],
    queryFn: () => get<TocNode[]>(endpoints.bookToc(bookId)),
  });
}

export function useExtractions(bookId: number) {
  return useQuery({
    queryKey: ["books", bookId, "extractions"],
    queryFn: () => get<ExtractionSummary[]>(endpoints.bookExtractions(bookId)),
  });
}

export function useExtraction(id: number | null) {
  return useQuery({
    queryKey: ["extractions", id],
    queryFn: () => get<ExtractionRow>(endpoints.extraction(id as number)),
    enabled: id !== null,
  });
}

export function useLibrarySummary() {
  const running = useHasRunningJob();
  return useQuery({
    queryKey: ["library", "summary"],
    queryFn: () => get<LibrarySummary>(endpoints.librarySummary),
    refetchInterval: running ? POLL_MS : false,
  });
}

function useInvalidatingMutation<TVars, TData>(fn: (vars: TVars) => Promise<TData>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries(),
  });
}

export const useScan = () =>
  useInvalidatingMutation(() => post<Record<string, number>>(endpoints.libraryScan));

export const useProcessPending = () =>
  useInvalidatingMutation(() => post<Job>(endpoints.libraryProcess));

export const useProcessBook = () =>
  useInvalidatingMutation((id: number) => post<Job>(endpoints.libraryProcessBook(id)));

export function useExperiments() {
  const running = useHasRunningJob();
  return useQuery({
    queryKey: ["experiments"],
    queryFn: () => get<Experiment[]>(endpoints.experiments),
    refetchInterval: running ? POLL_MS : false,
  });
}

export const useEmbed = () =>
  useInvalidatingMutation((name: string) => post<Job>(endpoints.experimentEmbed(name)));

export const usePromote = () =>
  useInvalidatingMutation((name: string) =>
    post<{ live_experiment: string }>(endpoints.experimentPromote(name)),
  );

export interface SearchParams {
  query: string;
  k: number;
  book_ids: number[] | null;
  levels: number[] | null;
}

export const useSearch = () =>
  useMutation({ mutationFn: (p: SearchParams) => post<SearchHit[]>(endpoints.search, p) });

export function useChatSessions() {
  return useQuery({
    queryKey: ["chat", "sessions"],
    queryFn: () => get<ChatSession[]>(endpoints.chatSessions),
  });
}

export function useChatMessages(sessionId: string | null) {
  return useQuery({
    queryKey: ["chat", "messages", sessionId],
    queryFn: () => get<ChatMessage[]>(endpoints.chatMessages(sessionId as string)),
    enabled: sessionId !== null,
  });
}

export function useDeleteChat() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => del(endpoints.chatSession(id)),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["chat"] }),
  });
}
