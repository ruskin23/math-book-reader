import type { components } from "./schema";

type S = components["schemas"];

export type Book = S["BookListItem"];
export type TocNode = S["TocNode"];
export type ExtractionRow = S["ExtractionRow"];
export type ExtractionSummary = S["ExtractionSummary"];
export type SearchHit = S["RetrievalResult"];
export type Job = S["Job"];
export type LibrarySummary = S["LibrarySummary"];

export type TocStatus = Book["toc_status"];
export type SegmentationStatus = Book["segmentation_status"];

export interface Experiment {
  name: string;
  live: boolean;
  embedder: string;
  chunker: string;
  store: string;
  retriever: string;
  runs: Record<string, number>;
}

export interface ChatSession {
  session_id: string;
  title: string;
  updated_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant" | "tool";
  name: string | null;
  text: string;
}

export type ChatEvent =
  | { type: "delta"; text: string }
  | { type: "tool_call"; name: string }
  | { type: "tool_output"; output: string }
  | { type: "done" }
  | { type: "error"; message: string };
