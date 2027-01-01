# RecallAI — Project Overview

## 1. What is the project?

RecallAI is a personal AI chat assistant, built with Python and Streamlit, that has **long-term memory**. Unlike a plain chatbot that forgets everything the moment you close the tab, RecallAI can store facts you explicitly ask it to remember, and bring them back up in later conversations — even in a brand-new session.

It is a working, deployed application: the code is on GitHub, and a live version runs at `https://recallai-sanjay.streamlit.app/`.

## 2. What problem does it solve?

Most simple LLM chat wrappers are stateless — each session starts from zero, and "memory" (if it exists at all) is usually just the current conversation's message history stuffed back into the prompt. That history disappears when the session ends.

RecallAI solves this by separating three different things that are normally blurred together:
- **Short-term context** — the current conversation's messages (kept in the Streamlit session).
- **Conversation history** — past chats, saved to a small SQLite database so you can reopen them later.
- **Long-term memory** — specific facts, saved permanently (independent of any one conversation) and retrieved later based on *meaning*, not exact wording.

## 3. Why is this project useful?

It demonstrates a real, working pattern for building AI applications that personalize themselves over time, without retraining any model. The "learning" isn't done by fine-tuning an LLM — it's done by storing and retrieving relevant facts and feeding them back into the prompt at the right moment. This is the same basic idea used by commercial AI memory features, implemented here from scratch with open-source/free tools.

## 4. Who would use it?

- Anyone who wants a personal assistant that actually remembers their preferences, ongoing projects, or facts about them across days or weeks.
- As a portfolio/interview project, it's aimed at demonstrating applied understanding of vector databases, semantic search, and LLM application architecture — not at being a commercial product.

## 5. Main features (verified against the actual code)

- **Chat interface** with streaming responses (`app.py`).
- **Explicit long-term memory saving** — memory is stored only when the user says something like "remember this" or "save this" (`MEMORY_TRIGGERS` in `app.py`). This is a deliberate design choice explained in Phase 4 / `MAIN_CODE_EXPLANATION.md`.
- **Semantic memory search** — retrieves memories related to your current message by meaning, via vector similarity in Qdrant, not keyword matching.
- **Memory Dashboard** (`pages/1_Memory_Dashboard.py`) — search, view, edit and delete every stored memory, with a relevance score shown per search result.
- **Conversation history** — previous chats are listed in the sidebar and can be reopened (`conversation_store.py`, SQLite).
- **Settings page** (`pages/2_Settings.py`) — switch between three LLM providers (Groq, OpenAI, Ollama), change model and generation parameters, manage your own data.
- **Privacy controls** — clear your conversation history or all memories at any time.
- **Multi-visitor isolation in hosted mode** — when deployed publicly, each visitor gets their own memory space, either through an optional private "memory code" or a random per-session guest ID (`services.py`).

## 6. What makes it different from similar projects

- It does **not** use the "re-send the whole chat history in every prompt" trick that many toy chatbot demos use. It uses an actual vector database (Qdrant) and a dedicated memory library (Mem0) to store and retrieve facts independently of conversation length.
- It was deliberately built and then **hardened against real free-tier constraints** (Groq's token-per-minute rate limit, Streamlit Cloud's ephemeral/restarting filesystem) rather than just working in an ideal local demo. Several of the architecture decisions documented here exist specifically because of bugs found while deploying to free hosting — see `LIMITATIONS_AND_IMPROVEMENTS.md` and `STAR_METHOD_EXPLANATION.md` for that story.
- Memory-saving is **explicit and transparent** by design, not an automatic "AI decides what's important" black box — a deliberate trade-off explained in the architecture docs.

## 7. What this project is *not*

To stay honest and interview-safe:
- It is not a fine-tuned or custom-trained model. All "intelligence" comes from calling an existing LLM (Groq, OpenAI, or a local Ollama model) with a well-constructed prompt.
- The automated evaluation script (`evaluation/run_evaluation.py`) exists and is part of the repository, but **it has not yet been executed with a real API key to produce `eval_results.json`** at the time this documentation was written. Any claim about its results should say "not yet run" rather than invent numbers. See `LIMITATIONS_AND_IMPROVEMENTS.md`.
- It has not been tested at scale with many concurrent users; it was built and tested by one developer.
