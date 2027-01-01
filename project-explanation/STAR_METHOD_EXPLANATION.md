# RecallAI — Presentation Pitches and STAR Interview Story

## A note on personal contribution (read this first)

This project's code was built with AI coding assistance (Claude Code) as the implementation tool, directed by the project owner (GitHub account `SanjaySrivastav56`), who defined the requirements, made the product and cost decisions, deployed it, and personally tested the live app (including reporting the exact symptoms — "memory count stays 0," the Streamlit Cloud log text, screenshots of errors — that led to each fix). The commit history, the deployed app, and the decisions described below (what to build, what trade-offs to accept, what counts as "done") are the owner's own.

**When describing this project in an interview, be precise about what that means:**
- Own, truthfully claimable: the requirements and scope, the architecture decisions (three providers, explicit-save-only memory, in-memory storage trade-off, visitor isolation via hashed code), the debugging process (reading logs, forming hypotheses, verifying fixes by re-testing the live app), and the product judgment calls (e.g., rejecting Qdrant Cloud because it required a card).
- Not personally hand-written line-by-line: the Python code itself was generated with AI assistance rather than typed from scratch.
- If asked directly "did you write this code yourself," the honest answer is that it was built with AI pair-programming assistance, directed and tested by you — which is an increasingly normal and defensible way to build software, as long as it's stated plainly rather than implied otherwise.

The STAR story below is written to emphasize the parts that are genuinely yours: the decisions, the debugging, and the judgment — not to claim manual authorship of every line of code.

---

## Part 1 — Three presentation lengths

### Version 1 — 30-second introduction

"RecallAI is a personal AI chatbot I built that actually remembers things — not just within one conversation, but across separate sessions. If you tell it to remember something, it stores that as a real memory in a vector database, and brings it back up later based on meaning, not exact wording. It's live right now at a public URL, built with Python, Streamlit, Mem0 and Qdrant."

### Version 2 — 60–90 second explanation

"Most simple chatbots forget everything the moment you close the tab — any 'memory' they have is just the current conversation stuffed back into the prompt. I wanted to build something with actual long-term memory, so I built RecallAI: a Streamlit chat app backed by Mem0 for memory logic and Qdrant as the vector database. When you tell it to remember something, it stores that as a vector — basically a numeric fingerprint of the meaning — so later, when you ask a related question, it can find that memory by meaning rather than exact keywords, and feed it back into the AI's prompt to personalize the answer. It supports three different LLM providers — Groq, OpenAI, or a fully local Ollama model — so it can run for free. It's deployed for real: the code's on GitHub, and there's a live public demo anyone can try. Along the way I hit some real production issues — a Groq rate limit and a database lock bug on the free hosting tier — and fixing those actually shaped the final design more than the original plan did."

### Version 3 — 2-minute technical explanation

"RecallAI is a Streamlit-based AI chat assistant with persistent, long-term memory, built to separate three things that are usually blurred together in simple chatbot demos: short-term conversation context, saved conversation history, and genuine long-term memory.

Architecturally, when you send a message, the app first searches Qdrant — a vector database — through Mem0, for any stored memories related to what you just said, using semantic similarity rather than keyword matching. Those memories get injected into the system prompt, and then the message goes to the LLM — Groq by default, though OpenAI and a fully local Ollama model are also supported, all through the same OpenAI-compatible client code. If your message explicitly asked the assistant to remember something, that gets stored as a new memory afterward.

That last part — the explicit-save behavior — is actually the result of a real debugging process, not the original design. Early on, the app tried to automatically decide what was worth remembering from every message, using an LLM call to extract facts. That wasted API calls, so I moved to only doing that extraction when the user explicitly asked for it. But even then, it kept silently failing on the hosted demo. Reading the actual Streamlit Cloud logs showed a 413 error from Groq — the request was too large for the account's token-per-minute limit. It turned out Mem0's own built-in extraction prompt was around eight thousand tokens on its own, regardless of which model I used — so no model choice could fix it. The actual fix was to stop using that automatic extraction for explicit saves entirely, and just store the message directly — no extra LLM call, so there's no oversized request to fail in the first place.

I hit a second, similarly tricky bug around the same time: a stuck lock file in Qdrant's local storage, caused by how Streamlit Cloud restarts containers, plus a separate lock file from Mem0's own anonymous telemetry feature that I didn't even know existed until I found it in the library's source. Both got fixed — one by switching hosted storage to in-memory mode, the other by turning off Mem0's telemetry outright.

The result is a working, deployed app — live at a public URL, memory save/search/edit/delete all functioning, conversation history persisted separately, and documentation that's honest about what still doesn't work perfectly, like hosted memory not surviving a restart."

---

## Part 2 — STAR breakdown

### Situation

Most lightweight AI chatbot demos fake "memory" by re-sending the whole conversation history in every prompt — which isn't real memory, and falls apart the moment a session ends or a conversation gets long. I wanted to build something that actually separates short-term context from genuine long-term, cross-session memory, using the same basic architecture (vector embeddings + semantic retrieval) that real AI memory products use — and then actually deploy it publicly, rather than leave it as a local-only demo.

### Task

Build a working, deployed Streamlit chat application with: an LLM-backed chat interface, a real vector-database-backed long-term memory system (not a prompt trick), a dashboard to inspect/search/edit/delete memories, and support for free LLM providers so the whole thing could be run and shared with zero mandatory cost — all while staying within a hard constraint of no payment methods and no paid services.

### Action

- Chose Mem0 (memory logic) + Qdrant (vector storage) + Streamlit (UI), specifically because they let the whole stack run for free, with Qdrant able to run embedded with no separate server.
- Supported three interchangeable LLM providers (Groq, OpenAI, Ollama) behind one shared interface, by taking advantage of the fact that all three expose an OpenAI-compatible API.
- Deployed the app for real, to Streamlit Community Cloud, and a separate static project page to GitHub Pages — not just run locally.
- When early versions of the explicit-save memory feature silently failed in production, diagnosed the real cause from actual Streamlit Cloud logs rather than guessing: first a Groq 413 token-limit error traced to Mem0's own oversized built-in extraction prompt, then a separate Qdrant lock-file bug traced to both the app's own storage folder and, less obviously, to Mem0's own internal telemetry feature creating a second, independent lock-prone store.
- Made a deliberate architecture change in response — skip Mem0's automatic LLM-based extraction for explicit saves (`infer=False`) and store the message directly — accepting a real trade-off (less "polished" stored facts, no automatic duplicate detection) in exchange for actual reliability on a free API key, and documented that trade-off openly rather than hiding it.
- Rejected Qdrant Cloud (which would have given persistent hosted memory) specifically because its free tier requires a credit card, even though it wouldn't charge — a deliberate cost/privacy-conscious decision, accepting that hosted memory won't survive a restart as the honest consequence.

### Result

A working, publicly deployed AI assistant with real semantic memory: chat, explicit memory saving, semantic search, a full memory management dashboard, conversation history, and multi-visitor isolation on the public demo — all verified by actually using the live deployed app, not just a local test. The debugging process produced two concrete, specific, verifiable fixes (the Groq rate-limit fix and the Qdrant/telemetry lock-file fix), both confirmed by re-testing the live app afterward and seeing the memory counter and dashboard update correctly. The main open item, stated honestly rather than glossed over, is that the project's own automated evaluation script has not yet been run with a real API key to produce measured results — a clear, concrete next step rather than a hidden gap.

---

## Part 3 — Natural 60–90 second spoken answer (combining STAR with the technical story)

"I built RecallAI because I wanted to understand how real AI memory systems work, not just fake it with prompt tricks. It's a Streamlit chatbot backed by Mem0 and Qdrant — when you tell it to remember something, that gets stored as a vector and retrieved later by meaning, not exact wording, and I made sure it actually runs on entirely free infrastructure — Groq for the LLM, a local embedding model, no credit card anywhere.

The part I'm most proud of isn't the initial build, honestly — it's what happened after I deployed it. Memory-saving started silently failing on the public demo, and I had to actually dig into the Streamlit Cloud logs to find out why. It turned out Mem0's own built-in memory-extraction prompt was about eight thousand tokens on its own, which blew straight through my free Groq account's rate limit — no matter which model I picked. So I redesigned that part: instead of asking an LLM to decide what's worth remembering, the app now just stores exactly what you asked it to remember, directly, with zero extra LLM calls involved. I hit a second, trickier bug right after — a stuck database lock file, partly caused by a Mem0 telemetry feature I didn't even know existed until I read its source code.

Both got fixed, and I re-verified everything by actually testing the live deployed app afterward, not just assuming it worked. The one thing I'm upfront about not having done yet is running the project's own automated evaluation script with a real API key — it's built, it's ready, I just haven't executed it and reported the numbers yet."

---

## Part 4 — Unique opening lines (pick one)

- "Most chatbot demos that claim to 'remember' you are just re-sending your whole chat history back into the prompt — I wanted to build one that actually doesn't do that."
- "I built an AI assistant, deployed it publicly, and then spent more time debugging why its memory silently failed on a free hosting tier than I spent building the original feature — and that debugging is honestly the more interesting part of the story."
- "RecallAI started as a memory system for a chatbot, and became a lesson in how a free-tier rate limit and a stuck database lock file can both disguise themselves as 'the memory feature just doesn't work.'"

---

## Part 5 — Likely technical follow-ups and how to answer them

**"Why did you choose this approach (explicit-save, no auto-extraction) over letting the AI decide what to remember automatically?"**
Because the automatic version, which is Mem0's default behavior, turned out to be unreliable on a free API key — its own built-in extraction prompt was too large for the rate limit, independent of which model was used. Given the constraint of staying free, explicit + direct storage was the version that actually worked reliably, and it has the side benefit of being transparent: the user always knows exactly what got saved, because they asked for it.

**"What was your biggest technical challenge?"**
Diagnosing two different failures that looked similar on the surface (memory just silently not saving) but had unrelated root causes — one a token-rate-limit issue with the LLM provider, one a file-locking issue in the vector database's local storage mode, made worse by a library feature (Mem0's telemetry) that wasn't even part of this app's own code.

**"What did you personally implement, versus what came from libraries or AI assistance?"**
The actual Python code was built with AI coding assistance. What's genuinely mine: the requirements and scope, every architecture and trade-off decision described above, the testing of the live deployed app, and the diagnosis that connected each bug's symptom (from real logs and screenshots) to its actual cause.

**"What would you improve if you kept working on this?"**
Run the existing evaluation script with a real key and publish the actual pass/fail numbers — it's already written, just not yet executed.

**"What did you learn from building this?"**
That a feature working in a quick local test and a feature working reliably for a stranger on a free, rate-limited API key are genuinely different engineering problems — and that the fastest way to close that gap is to actually read the real error logs instead of guessing at fixes.

---

## Part 6 — Final polished combined answer (use this as the default spoken answer)

"RecallAI is a personal AI chatbot with real long-term memory — built with Streamlit, Mem0, and Qdrant, running entirely on free infrastructure like Groq and a local embedding model. Unlike chatbots that fake memory by replaying the whole conversation, it stores facts as vectors and retrieves them later by meaning.

What makes it a good engineering story isn't the initial build — it's that I actually deployed it publicly and then had to debug two real production failures using the live app's own logs. Memory-saving was silently failing, and it traced back to Mem0's own built-in extraction prompt being too large for my free-tier rate limit, no matter which model I used — so I redesigned that feature to store memory directly on request, with no extra AI call involved, which fixed it completely. I also found and fixed a separate database lock-file bug tied to how the free hosting platform restarts, including one cause I only found by reading a library's source code rather than its docs.

I'm upfront that this was built with AI coding assistance — the decisions, the debugging, and the trade-offs are mine, and the one thing I haven't done yet, which I say plainly rather than hide, is run the project's own automated evaluation script to get real, measured accuracy numbers instead of relying on manual testing."
