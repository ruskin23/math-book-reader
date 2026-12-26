import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { useChatMessages, useChatSessions, useDeleteChat } from "@/api/hooks";
import { streamChat } from "@/api/chatStream";
import type { ChatMessage } from "@/api/types";
import { Badge, Button, EmptyState, Input, PageHeader } from "@/components/ui";
import { cn } from "@/lib/cn";

const newSessionId = () => `chat-${Date.now()}`;

export function ChatPage() {
  const qc = useQueryClient();
  const sessions = useChatSessions();
  const deleteChat = useDeleteChat();
  const [sessionId, setSessionId] = useState<string>(newSessionId);
  const stored = useChatMessages(sessionId);

  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<ChatMessage[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  const messages = [...(stored.data ?? []), ...pending];

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [messages.length, pending]);

  const switchSession = (id: string) => {
    setSessionId(id);
    setPending([]);
    setError(null);
  };

  const send = async () => {
    const text = draft.trim();
    if (!text || streaming) return;
    setDraft("");
    setError(null);
    setStreaming(true);
    setPending([
      { role: "user", name: null, text },
      { role: "assistant", name: null, text: "" },
    ]);
    try {
      for await (const event of streamChat(sessionId, text)) {
        if (event.type === "delta") {
          setPending((cur) => {
            const last = cur[cur.length - 1];
            return last?.role === "assistant"
              ? [...cur.slice(0, -1), { ...last, text: last.text + event.text }]
              : [...cur, { role: "assistant", name: null, text: event.text }];
          });
        } else if (event.type === "tool_call") {
          setPending((cur) => [
            ...cur.slice(0, -1),
            { role: "tool", name: event.name, text: "" },
            { role: "assistant", name: null, text: "" },
          ]);
        } else if (event.type === "error") {
          setError(event.message);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setStreaming(false);
      await qc.invalidateQueries({ queryKey: ["chat"] });
      setPending([]);
    }
  };

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Chat"
        subtitle="Ask questions; answers cite the indexed textbooks."
        actions={<Button onClick={() => switchSession(newSessionId())}>New chat</Button>}
      />
      <div className="grid min-h-0 flex-1 grid-cols-[240px_minmax(0,1fr)]">
        <ul className="overflow-auto border-r border-line p-2">
          {sessions.data?.map((s) => (
            <li key={s.session_id} className="group flex items-center">
              <button
                type="button"
                onClick={() => switchSession(s.session_id)}
                className={cn(
                  "min-w-0 flex-1 truncate rounded-md px-3 py-1.5 text-left text-sm",
                  s.session_id === sessionId
                    ? "bg-sunken font-medium"
                    : "text-muted hover:text-ink",
                )}
              >
                {s.title}
              </button>
              <button
                type="button"
                aria-label="Delete chat"
                className="px-2 text-muted opacity-0 hover:text-bad group-hover:opacity-100"
                onClick={() => {
                  deleteChat.mutate(s.session_id);
                  if (s.session_id === sessionId) switchSession(newSessionId());
                }}
              >
                ×
              </button>
            </li>
          ))}
        </ul>

        <div className="flex min-h-0 flex-col">
          <div className="flex-1 overflow-auto px-6 py-4">
            {messages.length === 0 ? (
              <EmptyState title="Ask something about your textbooks" />
            ) : (
              <div className="mx-auto max-w-3xl space-y-4">
                {messages.map((m, i) =>
                  m.role === "tool" ? (
                    <div key={i}>
                      <Badge tone="info">searched · {m.name}</Badge>
                    </div>
                  ) : (
                    <div key={i} className={cn("flex", m.role === "user" && "justify-end")}>
                      <div
                        className={cn(
                          "max-w-[85%] whitespace-pre-wrap rounded-lg px-4 py-2.5",
                          m.role === "user"
                            ? "bg-accent text-accent-ink"
                            : "border border-line bg-surface",
                        )}
                      >
                        {m.text || (streaming ? "…" : "")}
                      </div>
                    </div>
                  ),
                )}
                <div ref={bottom} />
              </div>
            )}
          </div>

          {error && (
            <p className="border-t border-line bg-bad-bg px-6 py-2 text-sm text-bad">{error}</p>
          )}
          <form
            className="flex gap-2 border-t border-line p-4"
            onSubmit={(e) => {
              e.preventDefault();
              void send();
            }}
          >
            <Input
              className="flex-1"
              placeholder="Ask a question"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              disabled={streaming}
            />
            <Button variant="primary" type="submit" disabled={streaming || !draft.trim()}>
              Send
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}
