# RecallAI — Important Code Explained

This covers only the code that matters for understanding and defending the project. It does not walk through every line or every file.

---

## 1. `config.py` — central configuration

**What it does:** Reads settings (from `data/settings.json`) and API keys (from `.env` locally, or Streamlit's `st.secrets` when hosted), and builds the configuration dictionaries that `ChatEngine` and `MemoryManager` need.

**Why it's required:** Every other module depends on it for "which provider am I using, and what's the key." Centralizing this avoids scattering `os.getenv()` calls everywhere.

**Key function — `_get_vector_store_config()`:**

```python
def _get_vector_store_config(embed_dims):
    config = {"collection_name": "recallai_memories", "embedding_model_dims": embed_dims}
    url = _get_secret("QDRANT_URL")
    if url:
        config.update(url=url, api_key=_get_secret("QDRANT_API_KEY"))
    elif is_public_mode():
        config.update(path=":memory:")
    else:
        config.update(path=str(DATA_DIR / "qdrant"), on_disk=True)
    return {"provider": "qdrant", "config": config}
```

This one function decides between three different Qdrant modes (cloud / in-memory / local disk) based on where the app is running. The `:memory:` branch exists specifically because of a bug found during deployment — see the "Challenges" note at the end of this file.

**What would happen if removed:** Nothing else would know how to talk to Qdrant, an LLM provider, or where to find API keys — the app simply couldn't start.

---

## 2. `chat_engine.py` — talking to the LLM

**What it does:** `ChatEngine` wraps the `openai` Python SDK (pointed at whichever provider's `base_url`) and builds the actual list of messages sent to the model.

**Key logic — injecting memories into the system prompt:**

```python
def _build_system_prompt(self, memories):
    memory_context = ""
    if memories:
        lines = [f"- {mem.get('memory','')}" for mem in memories if mem.get("memory")]
        if lines:
            memory_context = MEMORY_SECTION.format(memories="\n".join(lines))
    return SYSTEM_PROMPT.format(memory_context=memory_context)
```

This is the actual mechanism of "personalization": relevant memories (already found by Qdrant's similarity search) are formatted as a bullet list and inserted into the system prompt before the LLM ever sees the user's new message. The LLM isn't aware of Qdrant or Mem0 at all — from its point of view, it's just been told some facts about the user in its instructions.

**Why streaming:** `generate_response_stream()` uses `stream=True` and yields chunks as they arrive, which is what lets the UI show the reply appearing word-by-word instead of waiting for the full response.

**What would happen if removed:** There would be no chat functionality at all — this is the only place the app actually calls an LLM for a conversational reply.

---

## 3. `memory_manager.py` — wrapping Mem0

**What it does:** A deliberately thin wrapper (`MemoryManager`) around the `mem0` library's `Memory` class. Every method (`add_memory`, `search_memories`, `get_all_memories`, `update_memory`, `delete_memory`, `delete_all_memories`) catches exceptions and logs them instead of letting them crash the Streamlit app — important because external services (the LLM, the embedding model, the vector store) can fail for reasons outside this app's control.

```python
def add_memory(self, messages, user_id, infer=True):
    if not self.available:
        return None
    try:
        return self.memory.add(messages, user_id=user_id, infer=infer)
    except Exception as e:
        logger.error("Failed to add memory: %s", e)
        return None
```

**Why `infer` matters:** Mem0's `add()` method has two modes:
- `infer=True` (Mem0's default): sends the message to an LLM with Mem0's own built-in "extract the facts worth remembering" instructions, then decides whether to add a new memory or update an existing one. This is the "smart" mode, but that built-in instruction prompt is large on its own (several thousand tokens), which matters on a rate-limited free API key (see below).
- `infer=False`: stores the given message directly as a memory, with no LLM call at all.

This app calls `add_memory(..., infer=False)` only when the user's message explicitly asks to remember something (see `app.py` below) — so there's no automatic background extraction running on every message.

**What would happen if removed:** `app.py` and both pages would need to call the `mem0` library directly and handle its exceptions themselves — this file's whole purpose is to avoid repeating that everywhere.

---

## 4. `app.py` — the chat page and the explicit-save logic

**Key logic — deciding when to save a memory:**

```python
MEMORY_TRIGGERS = (
    "remember", "save this", "save that", "save it", "don't forget",
    "dont forget", "keep this in mind", "note this down", "memorize",
)

def _wants_memory_save(text):
    lowered = text.lower()
    return any(trigger in lowered for trigger in MEMORY_TRIGGERS)
```

And where it's used, after the LLM has replied:

```python
changes = []
if _wants_memory_save(prompt):
    result = mm.add_memory(
        [{"role": "user", "content": prompt}],
        user_id=user_id,
        infer=False,
    )
    if isinstance(result, dict):
        changes = result.get("results", [])
    elif isinstance(result, list):
        changes = result
if changes:
    st.session_state.memory_notice = "Memory saved: " + "; ".join(c.get("memory", "") for c in changes)
```

**Why this exists (this is an important interview point — it was not the first design):**

1. **Version 1** called Mem0's full automatic extraction (`infer=True`) on *every single message*. This used an LLM call per message just to decide if anything was worth remembering, which wasted API quota.
2. **Version 2** restricted that automatic extraction to only run when the user's message contained a trigger phrase. This cut down calls a lot, but the extraction step itself still failed: Mem0's built-in extraction prompt is large enough on its own (~8,300 tokens observed in production logs) that it exceeded the Groq free tier's 8,000-token-per-minute limit, so the save silently failed every time, regardless of which Groq model was selected.
3. **Version 3 (current)**: when the user explicitly asks to remember something, store the message directly with `infer=False` — no LLM call, no token-budget risk, fully reliable on a free API key. The trade-off is that the stored memory is the user's literal phrasing rather than an LLM-polished fact, and there's no automatic duplicate-detection for this path (explained honestly in `LIMITATIONS_AND_IMPROVEMENTS.md`).

**What would happen if removed:** The app would either save nothing (if the trigger check were removed without a replacement) or go back to saving on every message (if it were removed entirely), re-introducing the wasted-calls problem from version 1.

---

## 5. `services.py` — shared resources and per-visitor isolation

**Key logic — one shared memory manager per process, keyed by config:**

```python
@st.cache_resource
def _memory_manager(config_json):
    return MemoryManager(json.loads(config_json))

def get_memory_manager():
    config = get_mem0_config(load_settings())
    return _memory_manager(json.dumps(config, sort_keys=True))
```

**Why this matters:** Local-mode Qdrant only allows a single client to open a given storage folder at a time. Streamlit reruns the whole script on every user interaction and on every page switch, so without caching, the app would try to open a second client on the same folder and crash. `st.cache_resource` makes sure only one `MemoryManager` instance exists per unique configuration, shared across all pages and reruns in that process.

**Key logic — who is "the current user":**

```python
def current_user_id():
    if not is_public_mode():
        return load_settings().get("user_id", "default_user")
    code = st.session_state.get("memory_code", "")
    if len(code) >= MIN_CODE_LENGTH:
        return "code_" + hashlib.sha256(code.encode()).hexdigest()[:32]
    if "guest_id" not in st.session_state:
        st.session_state.guest_id = "guest_" + uuid.uuid4().hex
    return st.session_state.guest_id
```

This is what keeps different visitors on the public demo from seeing each other's memories and chat history, without building a login system. It is the single function that both the chat page and the Memory Dashboard page call before reading or writing any data.

**What would happen if removed:** On the hosted demo, every visitor would share the exact same memories and chat history — a real privacy problem that was actually present in an early version of this project before `services.py` was introduced (confirmed in the project's own commit history).

---

## 6. `conversation_store.py` — chat history

A small, self-contained SQLite wrapper. Two tables: `conversations` (one row per chat, with a title and timestamps) and `messages` (one row per message, linked by `conversation_id`). Straightforward CRUD; the one notable detail is the `user_id` column being added to `conversations` via an `ALTER TABLE` check on startup (a simple, manual schema migration) so that existing databases don't break when the multi-user feature was added later.
