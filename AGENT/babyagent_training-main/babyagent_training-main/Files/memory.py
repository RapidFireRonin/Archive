"""
memory.py — Persistent key-value memory backed by SQLite with FTS5 full-text search.

Public API (all agent-callable):
    mem_remember(key, value, tags)  → upsert
    mem_recall(query)               → FTS search
    mem_list()                      → full dump
    mem_delete(key)                 → remove one entry
    mem_stats()                     → summary counts
"""
from __future__ import annotations
import sqlite3
import datetime
from typing import Optional

from config import MEM_DB_PATH


# ═══════════════════════════════════════════════════════════════════════════════
# §1  CONNECTION & SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(MEM_DB_PATH)
    con.row_factory = sqlite3.Row
    return con


_SCHEMA = """
    CREATE TABLE IF NOT EXISTS memories (
        id      INTEGER PRIMARY KEY,
        key     TEXT NOT NULL COLLATE NOCASE,
        value   TEXT NOT NULL,
        tags    TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL,
        hits    INTEGER NOT NULL DEFAULT 0
    );

    CREATE UNIQUE INDEX IF NOT EXISTS memories_key ON memories(key);

    CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
        key, value, tags,
        content='memories',
        content_rowid='id'
    );

    -- Keep FTS in sync with the base table
    CREATE TRIGGER IF NOT EXISTS mem_ai AFTER INSERT ON memories BEGIN
        INSERT INTO memories_fts(rowid, key, value, tags)
        VALUES (new.id, new.key, new.value, new.tags);
    END;

    CREATE TRIGGER IF NOT EXISTS mem_au AFTER UPDATE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, key, value, tags)
        VALUES ('delete', old.id, old.key, old.value, old.tags);
        INSERT INTO memories_fts(rowid, key, value, tags)
        VALUES (new.id, new.key, new.value, new.tags);
    END;

    CREATE TRIGGER IF NOT EXISTS mem_ad AFTER DELETE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, key, value, tags)
        VALUES ('delete', old.id, old.key, old.value, old.tags);
    END;
"""


def init_memory() -> None:
    """Create tables and triggers if they don't exist. Safe to call on every startup."""
    with _conn() as con:
        con.executescript(_SCHEMA)


# ═══════════════════════════════════════════════════════════════════════════════
# §2  PUBLIC TOOLS  (agent-callable)
# ═══════════════════════════════════════════════════════════════════════════════

def mem_remember(key: str, value: str, tags: str = "") -> str:
    """Upsert a named memory entry.

    key   : Short, unique identifier — e.g. 'peninsula_cpr_login_url'
    value : The information to store — facts, site structure, passwords, workflow notes
    tags  : Comma-separated categories — e.g. 'site,credentials,peninsula_cpr'

    Always call recall() first to check if the key already exists before creating a new one.
    Use this after every successful workflow discovery to capture what you learned."""
    now = datetime.datetime.utcnow().isoformat()
    with _conn() as con:
        row = con.execute("SELECT id FROM memories WHERE key=?", (key,)).fetchone()
        if row:
            con.execute(
                "UPDATE memories SET value=?, tags=?, updated=? WHERE key=?",
                (value, tags, now, key),
            )
            return f"✅ Updated memory: '{key}'"
        con.execute(
            "INSERT INTO memories(key, value, tags, created, updated) VALUES(?,?,?,?,?)",
            (key, value, tags, now, now),
        )
        return f"✅ Saved memory: '{key}'"


def mem_recall(query: str) -> str:
    """Full-text search across all memory entries. Returns up to 10 ranked results.

    Always call this at the START of any repeated task to surface relevant context.
    Also call it before starting a workflow to check if you've already learned it.

    query : Natural language query — e.g. 'peninsula CPR create class steps'"""
    with _conn() as con:
        try:
            rows = con.execute(
                """
                SELECT m.key, m.value, m.tags, m.hits
                FROM memories_fts f
                JOIN memories m ON m.id = f.rowid
                WHERE memories_fts MATCH ?
                ORDER BY rank
                LIMIT 10
                """,
                (query,),
            ).fetchall()
        except sqlite3.OperationalError:
            # FTS query syntax error — fall back to LIKE
            q = f"%{query}%"
            rows = con.execute(
                """
                SELECT key, value, tags, hits FROM memories
                WHERE key LIKE ? OR value LIKE ? OR tags LIKE ?
                ORDER BY hits DESC LIMIT 10
                """,
                (q, q, q),
            ).fetchall()

        if not rows:
            return f"No memories found for '{query}'."

        # Bump recall counters
        for r in rows:
            con.execute("UPDATE memories SET hits=hits+1 WHERE key=?", (r["key"],))

        lines = []
        for i, r in enumerate(rows, 1):
            tag_str = f"  [tags: {r['tags']}]" if r["tags"] else ""
            lines.append(f"[{i}] {r['key']}: {r['value']}{tag_str}  (recalled {r['hits']}×)")
        return "\n".join(lines)


def mem_list() -> str:
    """Return ALL stored memories sorted by recall frequency then recency.

    Use this when you want a complete picture of what the agent already knows."""
    with _conn() as con:
        rows = con.execute(
            "SELECT key, value, tags, hits, updated FROM memories ORDER BY hits DESC, updated DESC"
        ).fetchall()

    if not rows:
        return "No memories stored yet."

    lines = []
    for i, r in enumerate(rows, 1):
        snippet  = r["value"][:80] + ("…" if len(r["value"]) > 80 else "")
        tag_str  = f"  [tags: {r['tags']}]" if r["tags"] else ""
        date_str = r["updated"][:10]
        lines.append(
            f"[{i}] {r['key']}: {snippet}{tag_str}  (recalled {r['hits']}×, {date_str})"
        )
    return "\n".join(lines)


def mem_delete(key: str) -> str:
    """Permanently delete a single memory entry by exact key name.

    key : Exact key string as stored (case-insensitive)."""
    with _conn() as con:
        n = con.execute("DELETE FROM memories WHERE key=?", (key,)).rowcount
    return f"🗑 Deleted memory: '{key}'." if n else f"⚠ No memory found with key '{key}'."


def mem_stats() -> str:
    """Return a brief summary: total memories, top 5 most recalled."""
    with _conn() as con:
        total = con.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
        top   = con.execute(
            "SELECT key, hits FROM memories ORDER BY hits DESC LIMIT 5"
        ).fetchall()
    if not total:
        return "Memory store is empty."
    top_str = ", ".join(f"{r['key']} ({r['hits']}×)" for r in top)
    return f"Memory: {total} entries stored. Top recalled: {top_str}"


# ═══════════════════════════════════════════════════════════════════════════════
# §3  INITIALISE ON IMPORT
# ═══════════════════════════════════════════════════════════════════════════════
init_memory()
