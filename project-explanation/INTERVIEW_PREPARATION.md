# RecallAI — Interview Preparation

Every answer here is grounded in what the actual code does. Where something is a judgment or an open question, that's said explicitly rather than invented.

---

## 1. Basic project questions

**Q: What is RecallAI?**
A personal AI chat assistant built with Python and Streamlit that has real long-term memory: it can store facts on request, search them by meaning using a vector database, and use them to personalize later conversations — even in a new session.
*Follow-up:* "Is this a product?" — No, it's a portfolio/learning project, built and deployed to demonstrate the architecture, not to serve real users at scale.

**Q: What problem does it solve?**
Plain chatbots forget everything once a session ends. RecallAI separates short-term conversation context from genuine long-term memory, storing facts independently of any one conversation.

**Q: Who is it for?**
Primarily a demonstration project — built to learn and show how memory-augmented LLM applications are built, not a commercial product.

---

## 2. Architecture and workflow questions

**Q: Walk me through what happens when I send a message.**
See `ARCHITECTURE.md` section 4 for the exact step-by-step: message appended to session state -> Qdrant searched for relevant memories via Mem0 -> those memories injected into the system prompt -> LLM streams a reply -> if the message asked to "remember" something, it's stored directly -> the conversation is saved to SQLite.
*Follow-up:* "Where does retrieval happen — before or after the LLM call?" — Before. Memories are searched first, so they can be included in the prompt sent to the LLM.

**Q: How do you keep short-term context, conversation history, and long-term memory separate?**
Short-term context is `st.session_state.messages` (resets each session). Conversation history is in SQLite, keyed by a conversation ID, so past chats can be reopened. Long-term memory is in Qdrant via Mem0, keyed by user ID, independent of any specific conversation.

**Q: How does multi-user isolation work on the public demo?**
`services.current_user_id()` — if a visitor enters an 8+ character "memory code," their user ID is a SHA-256 hash of that code; otherwise they get a random per-session guest ID. Both the memory store and the conversation store are queried by this user ID.
*Follow-up:* "Is that secure?" — It's lightweight isolation, not real authentication. Anyone who learns another visitor's code could access their data. This is disclosed as a limitation, not hidden.

---

## 3. Programming and code questions

**Q: Why does `MemoryManager` catch every exception instead of letting errors propagate?**
Because memory operations depend on external services (an LLM, an embedding model, a vector store) that can fail for reasons outside this app's control (rate limits, network issues). Swallowing and logging these errors means a memory-related failure degrades gracefully (chat still works) instead of crashing the whole app.
*Follow-up:* "Isn't that risky — could it hide bugs?" — Yes, that's a real trade-off. It's mitigated by logging every failure, which is exactly how the Groq rate-limit bug (below) was actually diagnosed — from the logs, not by guessing.

**Q: Explain the `_wants_memory_save` function and why it exists.**
It's a simple substring check against a tuple of trigger phrases ("remember", "save this", etc.) on the user's message. It exists because the first version tried to extract a memory from every message using an LLM call, which wasted API quota; this function lets the app only do that work when the user actually asks for it.

**Q: Why is `@st.cache_resource` used in `services.py`?**
Streamlit reruns the whole script on most interactions. Local-mode Qdrant only allows one client to hold a given storage folder open at a time, so without caching, a rerun would try to open a second client on the same folder and crash. `st.cache_resource` ensures one shared instance per unique configuration.
*Follow-up:* "What's the cache key?" — A JSON-serialized, sorted version of the Mem0 config dictionary, so a settings change (e.g., switching provider) produces a new cache entry.

---

## 4. Database and API questions

**Q: Why SQLite instead of a real database server?**
Chat history here is simple (two tables, no complex joins, no high concurrency) and scoped to a single app instance — SQLite's single-file simplicity avoids running and paying for a separate database server.

**Q: What's stored in Qdrant vs. SQLite?**
Qdrant stores long-term memories as vectors (with the memory text and metadata as payload). SQLite stores conversation history (conversations + individual messages), which is structured, relational data with no need for semantic search.

**Q: Is there a REST API?**
No separate API layer — Streamlit's Python functions directly call the other modules in-process. There's no HTTP boundary between "frontend" and "backend" here, because Streamlit doesn't require one for an app of this shape.

**Q: How are API keys kept out of version control?**
`.env` (local) and Streamlit's `st.secrets` (hosted) are both gitignored / kept outside the repository. `config.py`'s `_get_secret()` checks environment variables first, then `st.secrets`, so the same code works in both environments without branching logic elsewhere.

---

## 5. Technology-selection questions

**Q: Why Mem0 instead of building the memory logic yourself?**
Mem0 already implements the add/search/update/delete workflow against a vector store, including (in its default mode) LLM-based fact extraction and conflict resolution. Building this from scratch would mean re-implementing logic Mem0 already provides, for no real benefit at this project's scale.

**Q: Why Qdrant over Pinecone/Chroma/FAISS?**
Primarily because it's directly supported by Mem0, and it has a genuinely free local/in-memory mode with no server to run — important for a project with a "no paid services" constraint.

**Q: Why three LLM providers instead of just one?**
To make the project genuinely free-to-run (Groq or Ollama, no payment needed) while still supporting higher-quality paid responses (OpenAI) if the user wants them. All three work through the same code because they share an OpenAI-compatible API shape.

---

## 6. AI/ML questions

**Q: Is this project using a fine-tuned model?**
No. It calls existing, pre-trained LLMs (via Groq, OpenAI, or Ollama) and pre-trained embedding models (HuggingFace's `all-MiniLM-L6-v2` or OpenAI's `text-embedding-3-small`). The "learning" is entirely at the data layer — storing and retrieving facts — not at the model layer.

**Q: How does semantic search actually work here?**
Text is converted into a fixed-length numeric vector (embedding) such that semantically similar text produces vectors that are close together (by cosine similarity, in Qdrant). A search query is embedded the same way, and Qdrant returns the stored memories whose vectors are closest to it — this is how "what do I like to eat" can match a memory saved as "I enjoy pizza" despite no shared words.

**Q: What's the risk of embedding-model mismatch?**
Different embedding models produce vectors of different sizes (384 dimensions for the local HuggingFace model vs. 1536 for OpenAI's). Switching providers makes old memories incompatible with the new vector space — this is a documented limitation, not handled automatically.

---

## 7. Testing and debugging questions

**Q: How did you verify the memory system actually works, rather than just claiming it does?**
By manually testing the real, deployed flow: sending a message with "remember this," confirming the sidebar's memory counter increased and a "Memory saved" toast appeared, then confirming the memory showed up in the Memory Dashboard and could be found by a related (not identical) search query. There is also a dedicated evaluation script (`evaluation/run_evaluation.py`) designed to automate exactly this kind of check, but **it has not yet been executed with a real API key**, so there are no automated pass/fail numbers to quote yet — see `LIMITATIONS_AND_IMPROVEMENTS.md`.

**Q: Describe a real bug you found and fixed in this project.**
This is directly covered in `STAR_METHOD_EXPLANATION.md` — the short version: the hosted demo's memory-saving silently failed with no visible error to the user. Reading the actual Streamlit Cloud logs showed a `413` error from Groq: "Request too large... tokens per minute (TPM): Limit 8000, Requested 8309." The cause was Mem0's own built-in fact-extraction prompt being ~8,300 tokens on its own, regardless of which model was used. The fix was to stop using that automatic extraction for explicit saves and store the message directly instead (`infer=False`), which removed the oversized request entirely rather than trying to shrink it.

**Q: What other bug did you hit during deployment?**
A Qdrant local-storage lock-file bug: a hard container restart on Streamlit Cloud could leave a `.lock` file stuck in the vector store's folder, so the next boot refused to open it ("already accessed by another instance"), breaking memory for every visitor until manually rebooted. Separately, Mem0's own anonymous telemetry feature kept an independent local Qdrant store (`~/.mem0/migrations_qdrant`) that hit the exact same kind of lock problem. Fixed by switching hosted-mode storage to in-memory Qdrant, and disabling Mem0's telemetry (`MEM0_TELEMETRY=False`) so it stops creating that separate store at all.

---

## 8. Deployment and scalability questions

**Q: How is this deployed?**
Code on GitHub; the running app on Streamlit Community Cloud (free tier, auto-deploys on push); a separate static project-showcase page on GitHub Pages (deployed via GitHub Actions). Full detail in `EXECUTION_AND_DEPLOYMENT.md`.

**Q: Would this scale to many concurrent users?**
Not well in its current hosted form — it's a single free-tier instance with in-memory storage and a shared API key whose rate limit every visitor draws from. It was built to demonstrate the architecture and survive being shared publicly for demos, not to serve production-scale traffic. Real scaling would need a persistent, properly provisioned vector database (e.g., paid Qdrant Cloud) and per-user API quota management.

**Q: Why doesn't hosted memory persist across restarts?**
Deliberate trade-off to avoid a credit-card requirement (Qdrant Cloud's free tier asks for one, even though it doesn't charge) and to avoid the disk-based lock-file bug. Documented openly as a limitation rather than something to hide.

---

## 9. Real-world scenario questions

**Q: A user says the rate limit is being hit constantly — what would you check first?**
Check the actual Streamlit Cloud logs for the exact error (this is literally how the real Groq 413 bug was diagnosed in this project) rather than guessing. Then check whether it's the chat LLM call or a memory-related call causing it, since they use different token budgets.

**Q: A user reports their memories disappeared after some time.** What's the likely cause here?
On the hosted demo specifically: the app restarted (inactivity sleep, redeploy, or manual reboot) and hosted storage is in-memory by design — expected behavior, documented in the README and in `LIMITATIONS_AND_IMPROVEMENTS.md`. Locally, this shouldn't happen since storage is on-disk there.

**Q: How would you add a second environment (staging) for this?**
Deploy a second Streamlit Cloud app from the same repository (perhaps a different branch), with its own secrets and its own Qdrant configuration — no code changes needed, since all of this is already externalized into `config.py`/secrets.

---

## 10. Challenges and future improvements

**Q: What was the biggest technical challenge?**
Diagnosing why memory-saving silently failed on the hosted demo with no visible error — it required reading the actual application logs on Streamlit Cloud, tracing the failure to Mem0's internal behavior (not this project's own code) via its error messages, and understanding a second, unrelated library feature (Mem0's telemetry) that happened to cause a very similar-looking symptom (a stuck lock file) for a completely different reason. See `STAR_METHOD_EXPLANATION.md` for the full story.

**Q: What would you improve first if you kept working on this?**
Running the existing evaluation script and publishing real numbers — it's already built, just not yet executed, and it's the single fastest way to replace "I tested it manually" with actual measured results.

**Q: What did you learn building this?**
That "it works in a quick local test" and "it works reliably for a stranger on a free hosting tier with a free API key" are genuinely different bars, and that reading actual logs (not assuming) is what closes that gap.
