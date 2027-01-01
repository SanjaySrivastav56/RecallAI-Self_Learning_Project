# RecallAI — Strengths, Limitations, and Future Improvements

## Strengths (what this project actually demonstrates)

- **Real semantic memory, not a prompt trick.** Facts are stored as vectors in Qdrant and retrieved by meaning (via Mem0), not by re-sending the entire chat history to the LLM every time.
- **Understanding of multi-provider LLM integration.** Three different providers (Groq, OpenAI, Ollama) are supported through one shared `ChatEngine` class, using the fact that all three expose an OpenAI-compatible API.
- **Real debugging under real constraints**, not just a clean local demo. Several design decisions in this codebase exist specifically because of production bugs found while deploying to free hosting (a Qdrant local-storage lock bug, and a Groq free-tier rate limit hit by Mem0's own built-in prompt) — both diagnosed from actual error logs and fixed in the code, not guessed at. This is arguably the most interview-relevant strength: it shows the difference between "it works on my machine" and "it works reliably for strangers on the internet with a free API key."
- **Privacy-conscious multi-user design** on the hosted demo: each visitor gets isolated memory and chat history without a full login system, via a hashed optional "private memory code."
- **Deliberate, explainable trade-offs**, not default settings left unexamined: the "only save memory on explicit request, and skip AI-based extraction" design is a documented decision with real reasoning behind it, not the initial approach.

## Honest limitations (current, as implemented today)

- **No automatic fact extraction for saved memories.** Because explicit saves use `infer=False`, memory is stored exactly as the user phrased it (e.g., "please remember that my name is Srivastav"), not rewritten into a clean fact like "User's name is Srivastav." This was a deliberate trade-off for reliability over polish (see `MAIN_CODE_EXPLANATION.md`).
- **No automatic duplicate detection on explicit saves.** Asking the assistant to remember the same fact twice creates two separate memory entries, since the `infer=False` path has no logic to check for existing similar memories. Duplicates can be removed manually from the Memory Dashboard.
- **Hosted memory is not permanent.** On the free Streamlit Cloud deployment, Qdrant runs in in-memory mode (see `EXECUTION_AND_DEPLOYMENT.md` for why), so memories are lost whenever the app restarts or goes to sleep from inactivity. Local runs, with on-disk Qdrant storage, do not have this limitation.
- **Groq's free tier has a real token-per-minute rate limit**, which this project hit directly in production. The current design avoids tripping it for memory saves, but very heavy, fast chat usage could still occasionally be throttled by Groq itself.
- **The automated evaluation script has not yet been run with a real API key.** `evaluation/run_evaluation.py` and `evaluation/eval_dataset.json` exist and are designed to test storage, retrieval, updates, deduplication, deletion, and cross-session persistence — but there is currently no `eval_results.json` in the repository. Any numbers quoted about the memory system's accuracy would be invented unless this is actually run and the real output reported. **This should be done before using this project's "evaluation results" as a talking point in an interview.**
- **Single-developer testing only.** The app has been manually tested (chat + memory save/search/dashboard flows, in both local and hosted modes) by its one developer; it has not been load-tested or used by a real group of people.
- **Embedding provider lock-in per deployment.** Switching between the local HuggingFace embedder and OpenAI's embedder changes the vector size, so existing memories become incompatible and must be cleared — there's no automatic re-embedding migration.
- **No authentication.** The "private memory code" system is a lightweight way to let one visitor find their own data again, not a real login/authentication system. Anyone who learns another visitor's code can read their memories.

## Future improvements (clearly proposed, not implemented)

These are ideas for later work, not things this project currently does:

- **Run the evaluation script and publish real results** in the README, replacing the current "not yet run" note — the most immediate, low-effort credibility improvement available.
- **Optional AI-assisted cleanup for explicit saves** — e.g., a lightweight, much shorter custom extraction prompt (instead of Mem0's large default one) that could still produce a cleaner fact without hitting the same rate limit, as a middle ground between `infer=True` and `infer=False`.
- **Real authentication** (e.g., simple email/password or OAuth) instead of the private-code scheme, if this were ever meant for real users rather than a demo/portfolio piece.
- **Qdrant Cloud integration for the hosted demo**, once a payment method is available, so hosted memories persist across restarts without the in-memory trade-off.
- **Rate-limit-aware retry/backoff** for LLM calls, so a temporary Groq throttling event degrades gracefully instead of just erroring.
- **Automated tests in CI** (e.g., a GitHub Actions workflow that runs the evaluation script on a schedule or on each push) instead of only manual runs.
- **Structured memory types** (e.g., distinguishing "preference" vs "fact" vs "correction") instead of storing everything as a flat text memory, which could improve both retrieval quality and the Memory Dashboard's presentation.
