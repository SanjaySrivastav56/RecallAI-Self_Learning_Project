# RecallAI — Architecture and Project Structure

## 1. Folder structure (only what matters)

```
RecallAI-Self_Learning_Project/
+-- app.py                      Main chat page (Streamlit entry point)
+-- chat_engine.py               Builds the LLM prompt and calls the LLM
+-- memory_manager.py            Thin wrapper around the Mem0 library
+-- conversation_store.py        SQLite-backed chat history
+-- config.py                    Settings, API keys, provider/Mem0 config
+-- services.py                  Shared, cached service instances + visitor isolation
+-- requirements.txt             Python dependencies
+-- .env.example                 Template for local API keys
+-- .streamlit/config.toml       Theme (dark, emerald/teal accent)
+-- pages/
|   +-- 1_Memory_Dashboard.py    View / search / edit / delete memories
|   +-- 2_Settings.py            Provider, model, generation settings, data management
+-- evaluation/
|   +-- eval_dataset.json        Test scenarios for the memory system
|   +-- run_evaluation.py        Script that runs those scenarios (not yet executed with a real key)
+-- docs/index.html              Static GitHub Pages showcase (separate from the running app)
+-- data/                        Created at runtime, not committed to git
    +-- qdrant/                  Local vector database files (local runs only)
    +-- conversations.db         Chat history
    +-- settings.json            Saved provider/model settings
```

Streamlit's convention is used here: `app.py` is the first/home page, and any file under `pages/` automatically becomes a second page in the sidebar navigation. There is no separate "frontend" and "backend" — Streamlit runs Python on the server and renders HTML/JS in the browser itself, so `app.py` and the `pages/` files are both the UI and the controller logic at once.

## 2. Main entry point

`app.py` is what Streamlit runs first. It:
1. Sets page config and injects custom CSS for the dark/emerald theme.
2. Initializes (and caches) the chat engine and memory manager.
3. Renders the sidebar (brand header, new-conversation button, memory-code input for public mode, memory/provider stat cards, recent conversations list).
4. Renders the main chat area and handles new messages.

## 3. High-level architecture diagram

```
                     +-----------------------------+
                     |        Streamlit UI          |
                     |  app.py  +  pages/*.py        |
                     +---------------+---------------+
                                     |
               +---------------------+---------------------+
               |                     |                      |
               v                     v                      v
     +------------------+  +------------------+   +----------------------+
     | ConversationStore |  |    ChatEngine     |   |    MemoryManager      |
     | (conversation_    |  | (chat_engine.py)  |   |  (memory_manager.py)  |
     |  store.py)        |  |                   |   |                       |
     | SQLite file        |  | Calls the LLM via |   | Thin wrapper around   |
     | (conversations.db) |  | OpenAI-compatible |   | the Mem0 library      |
     +------------------+  | client (Groq /    |   +-----------+-----------+
                             | OpenAI / Ollama)  |               |
                             +------------------+               v
                                                        +------------------+
                                                        |   Mem0 library    |
                                                        | (add / search /   |
                                                        |  update / delete)  |
                                                        +---------+---------+
                                                                  |
                                                +-----------------+-----------------+
                                                v                                    v
                                      +-------------------+              +-------------------+
                                      |  Embedding model    |              |   Qdrant (vector   |
                                      | (HuggingFace local   |              |   database)        |
                                      |  or OpenAI)          |              |  local disk,       |
                                      |                      |              |  in-memory (hosted),|
                                      |                      |              |  or Qdrant Cloud    |
                                      +-------------------+              +-------------------+
```

`config.py` sits underneath all of this, supplying configuration (API keys, which vector-store mode to use, which embedding model, which LLM) to both `ChatEngine` and `MemoryManager`. `services.py` is the layer that actually constructs and caches these objects so they are shared safely across Streamlit's multiple pages and reruns, and it decides *who* the current user is (important for keeping different visitors' data apart — see section 5).

## 4. Data flow: from user message to response, step by step

This is what actually happens in `app.py` when you type a message and press enter:

1. **Your message is appended** to `st.session_state.messages` (the in-memory conversation for this browser session) and shown immediately.
2. **Memory search**: `mm.search_memories(prompt, user_id=user_id)` asks Mem0 to look in Qdrant for any stored memories related to what you just said, ranked by similarity.
3. **Prompt construction**: `ChatEngine._build_messages()` builds the final message list sent to the LLM: a system prompt (with any relevant memories injected into it), the last 20 messages of conversation history, then your new message.
4. **LLM call**: `ChatEngine.generate_response_stream()` calls the configured LLM provider (Groq, OpenAI, or Ollama — all accessed through the same OpenAI-compatible client interface) and streams the reply back into the UI token by token.
5. **Explicit memory save**: `_wants_memory_save(prompt)` checks if your message contained a trigger phrase like "remember this". If so, `mm.add_memory([...], user_id=user_id, infer=False)` stores your message directly as a new memory — no extra LLM call is involved in this step (see `MAIN_CODE_EXPLANATION.md` for why).
6. **Conversation persisted**: the full message list for this conversation is saved to SQLite via `ConversationStore.save_conversation()`, so it shows up in "Recent Conversations" later.

## 5. Visitor isolation (multi-user behaviour on the hosted demo)

When the app runs publicly (`is_public_mode()` returns `True`, either because `PUBLIC_MODE=true` is set or the app detects it's running on Streamlit Cloud's `/mount/src` path), `services.current_user_id()` decides what "user" the current visitor is:

- If they typed a private memory code (8+ characters) in the sidebar, their user ID is a SHA-256 hash of that code — so the same code on a different device gets the same memories back.
- Otherwise, they get a random `guest_<uuid>` ID for that browser session only.

This keeps one visitor's chats and memories from leaking into another's, without requiring a login system.

## 6. External services and integrations

- **Groq / OpenAI / Ollama** — the actual "brain" that generates chat replies. All three are accessed through the same `openai` Python client, pointed at a different `base_url`, because Groq and Ollama both expose OpenAI-compatible APIs.
- **Mem0** (Python library, not a hosted service in this setup) — handles the logic of storing, searching, and updating memories.
- **Qdrant** — the vector database. Runs in one of three modes depending on where the app is deployed, controlled entirely in `config.py`:
  - **Local disk** (default for local runs): data persists in `data/qdrant/`.
  - **In-memory** (used automatically in hosted/public mode, unless Qdrant Cloud is configured): nothing is written to disk — chosen specifically to avoid a lock-file bug that broke the hosted app on every restart (see `LIMITATIONS_AND_IMPROVEMENTS.md`).
  - **Qdrant Cloud** (optional, if `QDRANT_URL`/`QDRANT_API_KEY` secrets are set): a real persistent remote database.
- **HuggingFace `all-MiniLM-L6-v2`** (default) or **OpenAI's `text-embedding-3-small`** (if an OpenAI key is present) — converts text into vectors for semantic search.

## 7. No separate database/API server

There is no separate backend API server and no standalone relational database server. SQLite is a single file on disk, and Qdrant in local/in-memory mode runs embedded inside the same Python process as the Streamlit app — there's no extra service to deploy or manage for a local run.
