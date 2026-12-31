import sqlite3
from datetime import datetime
from pathlib import Path


class ConversationStore:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                )
            """)
            columns = [r[1] for r in conn.execute("PRAGMA table_info(conversations)")]
            if "user_id" not in columns:
                conn.execute(
                    "ALTER TABLE conversations ADD COLUMN user_id TEXT NOT NULL DEFAULT 'default_user'"
                )

    def save_conversation(self, conv_id, messages, user_id, title=None):
        if not messages:
            return
        if title is None:
            for msg in messages:
                if msg["role"] == "user":
                    text = msg["content"]
                    title = (text[:47] + "...") if len(text) > 50 else text
                    break
            if not title:
                title = "Untitled"

        now = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            existing = conn.execute(
                "SELECT created_at FROM conversations WHERE id = ?", (conv_id,)
            ).fetchone()
            created = existing[0] if existing else now

            conn.execute(
                "INSERT OR REPLACE INTO conversations (id, title, created_at, updated_at, user_id) VALUES (?, ?, ?, ?, ?)",
                (conv_id, title, created, now, user_id),
            )
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
            for msg in messages:
                conn.execute(
                    "INSERT INTO messages (conversation_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
                    (conv_id, msg["role"], msg["content"], msg.get("timestamp", now)),
                )

    def get_conversations(self, user_id, limit=20):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM conversations WHERE user_id = ? ORDER BY updated_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_messages(self, conv_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
                (conv_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_conversation(self, conv_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
            conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))

    def clear_all(self, user_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM messages WHERE conversation_id IN "
                "(SELECT id FROM conversations WHERE user_id = ?)",
                (user_id,),
            )
            conn.execute("DELETE FROM conversations WHERE user_id = ?", (user_id,))

    def count_conversations(self):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()
        return row[0] if row else 0
