import json
from typing import Any

from agents.items import TResponseInputItem
from agents.memory.session import SessionABC
from agents.memory.session_settings import SessionSettings, resolve_session_limit

from .pool import Database


class PostgresSession(SessionABC):
    """Stores Agents SDK conversation items in chat_sessions / chat_messages."""

    def __init__(
        self, session_id: str, db: Database, session_settings: SessionSettings | None = None
    ) -> None:
        self.session_id = session_id
        self.session_settings = session_settings or SessionSettings()
        self._db = db

    async def get_items(self, limit: int | None = None) -> list[TResponseInputItem]:
        session_limit = resolve_session_limit(limit, self.session_settings)
        async with self._db.connection() as conn:
            if session_limit is None:
                cur = await conn.execute(
                    "SELECT message_data FROM chat_messages WHERE session_id = %s ORDER BY id",
                    (self.session_id,),
                )
                rows = await cur.fetchall()
            else:
                cur = await conn.execute(
                    """
                    SELECT message_data FROM chat_messages
                    WHERE session_id = %s ORDER BY id DESC LIMIT %s
                    """,
                    (self.session_id, session_limit),
                )
                rows = list(reversed(await cur.fetchall()))
        return [_decode(row["message_data"]) for row in rows]

    async def add_items(self, items: list[TResponseInputItem]) -> None:
        if not items:
            return
        async with self._db.connection() as conn:
            await conn.execute(
                "INSERT INTO chat_sessions (session_id) VALUES (%s) ON CONFLICT DO NOTHING",
                (self.session_id,),
            )
            async with conn.cursor() as cur:
                await cur.executemany(
                    "INSERT INTO chat_messages (session_id, message_data) VALUES (%s, %s::jsonb)",
                    [(self.session_id, json.dumps(item)) for item in items],
                )
            await conn.execute(
                "UPDATE chat_sessions SET updated_at = NOW() WHERE session_id = %s",
                (self.session_id,),
            )

    async def pop_item(self) -> TResponseInputItem | None:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                """
                DELETE FROM chat_messages
                WHERE id = (
                    SELECT id FROM chat_messages WHERE session_id = %s ORDER BY id DESC LIMIT 1
                )
                RETURNING message_data
                """,
                (self.session_id,),
            )
            row = await cur.fetchone()
        return _decode(row["message_data"]) if row else None

    async def clear_session(self) -> None:
        async with self._db.connection() as conn:
            await conn.execute("DELETE FROM chat_sessions WHERE session_id = %s", (self.session_id,))


def _decode(data: Any) -> TResponseInputItem:
    if isinstance(data, (bytes, bytearray)):
        data = data.decode("utf-8")
    if isinstance(data, str):
        return json.loads(data)
    return data


def message_text(item: dict) -> str:
    content = item.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


class ChatRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def sessions(self) -> list[dict]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT session_id, created_at, updated_at FROM chat_sessions ORDER BY updated_at DESC"
            )
            sessions = await cur.fetchall()
            cur = await conn.execute(
                """
                SELECT DISTINCT ON (session_id) session_id, message_data
                FROM chat_messages
                WHERE message_data->>'role' = 'user'
                ORDER BY session_id, id
                """
            )
            first = {r["session_id"]: message_text(r["message_data"]) for r in await cur.fetchall()}
        return [{**s, "title": (first.get(s["session_id"]) or "New chat")[:80]} for s in sessions]

    async def messages(self, session_id: str) -> list[dict]:
        """Display view of a conversation: user/assistant text and tool calls."""
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT message_data FROM chat_messages WHERE session_id = %s ORDER BY id",
                (session_id,),
            )
            items = [r["message_data"] for r in await cur.fetchall()]
        out: list[dict] = []
        for item in items:
            if item.get("type") == "function_call":
                out.append({"role": "tool", "name": item.get("name", "?"), "text": ""})
            elif item.get("role") in ("user", "assistant"):
                text = message_text(item)
                if text:
                    out.append({"role": item["role"], "name": None, "text": text})
        return out

    async def delete(self, session_id: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute("DELETE FROM chat_sessions WHERE session_id = %s", (session_id,))
