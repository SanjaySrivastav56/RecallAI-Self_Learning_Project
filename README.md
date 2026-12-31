# RecallAI - Self-Learning Personal AI Assistant

A personal AI assistant that remembers useful information across conversations and uses it to provide increasingly personalised, context-aware responses.

Built with Python, Streamlit, Mem0, and Qdrant.

🚀 **[Try RecallAI Now — Live Demo](https://recallai-sanjay.streamlit.app/)**
This chatbot is running online right now. Click the link above and start chatting — no installation needed. Works on laptop, phone, or any device with a browser.

🌐 **[Project Showcase Page](https://sanjaysrivastav56.github.io/RecallAI-Self_Learning_Project/)**

---

## Screenshots

| Chat Interface | Settings |
|:-:|:-:|
| ![Chat Page](screenshots/chat_page.jpg) | ![Settings Page](screenshots/settings_page.jpg) |

| Settings — Model & Data Management |
|:-:|
| ![Settings Bottom](screenshots/settings_bottom.jpg) |

---

## Features

- **Persistent Memory** - Remembers facts, preferences and goals across separate conversations
- **Semantic Search** - Retrieves relevant memories based on what you are asking about
- **Automatic Extraction** - Identifies useful information from conversations without saving everything
- **Memory Updates** - Recognises corrections and outdated information
- **Memory Dashboard** - View, search, edit and delete stored memories
- **Conversation History** - Browse and revisit past conversations
- **Privacy Controls** - Clear conversations and memories at any time
- **Multi-Provider Support** - Works with Groq (free), OpenAI, or Ollama (fully offline)

---

## Architecture

```
User Message
     |
     v
+------------------+       +------------------+
|   Streamlit UI   | <---> | Conversation     |
|   (app.py)       |       | Store (SQLite)   |
+------------------+       +------------------+
     |
     v
+------------------+       +------------------+
|   Chat Engine    | <---> |   LLM Provider   |
|  (chat_engine.py)|       | (Groq/OpenAI/    |
+------------------+       |  Ollama)         |
     |                     +------------------+
     v
+------------------+       +------------------+
|  Memory Manager  | <---> |   Mem0 Library   |
| (memory_manager) |       +------------------+
+------------------+              |
                                  v
                    +----------------------------+
                    |   Qdrant Vector Database   |
                    |   (local, on-disk storage) |
                    +----------------------------+
```

### How it works

1. **You send a message** - typed into the Streamlit chat interface.
2. **Memory search** - Mem0 searches Qdrant for memories relevant to your message using vector similarity.
3. **Prompt construction** - Relevant memories are injected into the system prompt alongside your conversation history.
4. **LLM response** - The LLM generates a personalised response with full memory context.
5. **Memory extraction** - Mem0 analyses the exchange and identifies facts worth remembering.
6. **Storage** - New memories are stored in Qdrant; existing ones are updated if the information changed.

### Technology choices

| Component | Technology | Why |
|-----------|-----------|-----|
| Frontend | Streamlit | Fast to build, interactive, good for data apps |
| Memory layer | Mem0 | Handles extraction, deduplication, updates automatically |
| Vector store | Qdrant (local) | Fast semantic search, runs locally without a server |
| LLM | Groq / OpenAI / Ollama | Configurable; Groq is free, Ollama is offline |
| Embeddings | OpenAI / HuggingFace / Ollama | Converts text to vectors for similarity search |
| Conversation store | SQLite | Simple, file-based, no setup needed |

---

## Local Setup

### Prerequisites

- Python 3.10 or later
- A Groq API key (free) **or** an OpenAI API key **or** Ollama installed locally

### 1. Clone and install

```bash
git clone https://github.com/SanjaySrivastav56/RecallAI-Self_Learning_Project.git
cd RecallAI-Self_Learning_Project

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

### 2. Configure API keys

Copy the example file and add your key:

```bash
copy .env.example .env       # Windows
# cp .env.example .env       # macOS/Linux
```

Edit `.env` and add at least one API key:

```env
# Free option - get a key at https://console.groq.com/keys
GROQ_API_KEY=gsk_your_key_here

# Optional - for higher quality embeddings (~$0.001 per session)
OPENAI_API_KEY=sk-your_key_here
```

### 3. Run

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`. Start chatting and RecallAI will begin remembering.

---

## Provider Options

### Groq (recommended to start)

- **Cost**: Free tier, rate-limited
- **Setup**: Get a key at [console.groq.com/keys](https://console.groq.com/keys)
- **Models**: openai/gpt-oss-120b, openai/gpt-oss-20b
- **Embeddings**: Uses OpenAI if `OPENAI_API_KEY` is set, otherwise falls back to local HuggingFace model

### OpenAI

- **Cost**: ~$0.01-0.05 per conversation (gpt-4o-mini)
- **Setup**: Get a key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- **Models**: gpt-4o-mini, gpt-4o
- **Embeddings**: OpenAI text-embedding-3-small (included)

### Ollama (fully offline)

- **Cost**: Free, runs on your hardware
- **Setup**: Install from [ollama.com/download](https://ollama.com/download)
- **Models**: llama3.2, mistral, mixtral
- **Embeddings**: nomic-embed-text (local)

```bash
# After installing Ollama:
ollama pull llama3.2
ollama pull nomic-embed-text
```

---

## How the Memory System Works

### Mem0

Mem0 is a memory management library that sits between your application and the vector database. When you call `memory.add(messages)`, Mem0:

1. Sends the conversation to the configured LLM
2. The LLM identifies facts worth remembering (e.g. "User prefers Python")
3. Mem0 searches existing memories for similar or conflicting information
4. If a match exists, it updates the existing memory instead of creating a duplicate
5. New facts are embedded (converted to vectors) and stored in Qdrant

This means you don't save every message. Mem0 extracts only the useful information.

### Qdrant

Qdrant is a vector database that stores memories as high-dimensional vectors. When you search for "What programming language does the user prefer?", Qdrant:

1. Converts your query into a vector using the same embedding model
2. Finds the stored memory vectors closest to your query vector (cosine similarity)
3. Returns the most relevant memories ranked by similarity score

In this project, Qdrant runs in **local mode** - no server or Docker needed. Data is stored on disk at `data/qdrant/` and survives restarts.

### Embeddings

Embeddings convert text into numerical vectors that capture meaning. Similar sentences produce similar vectors, which is how semantic search works. For example:

- "I like Python" and "My favourite language is Python" produce similar vectors
- "I like Python" and "I enjoy cooking" produce different vectors

The embedding model runs either via API (OpenAI) or locally (HuggingFace/Ollama).

### Data Flow

```
Conversation → Mem0 (LLM extracts facts) → Embedding Model → Qdrant (vector storage)
                                                                    |
New Question → Embedding Model → Qdrant (similarity search) → Relevant Memories
                                                                    |
LLM ← System Prompt + Memories + Question → Personalised Response
```

---

## Project Structure

```
RecallAI-Self_Learning_Project/
├── app.py                      # Main Streamlit app (chat interface)
├── chat_engine.py              # LLM interaction with memory augmentation
├── memory_manager.py           # Mem0 wrapper for memory operations
├── conversation_store.py       # SQLite conversation persistence
├── config.py                   # Configuration and provider management
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── .gitignore
├── .streamlit/
│   └── config.toml             # Streamlit theme settings
├── pages/
│   ├── 1_Memory_Dashboard.py   # Memory viewing, search, edit, delete
│   └── 2_Settings.py           # Provider and model configuration
├── evaluation/
│   ├── eval_dataset.json       # Test scenarios
│   └── run_evaluation.py       # Automated memory evaluation
└── data/                       # Created at runtime (gitignored)
    ├── qdrant/                 # Vector database storage
    ├── conversations.db        # Chat history
    └── settings.json           # User settings
```

---

## Evaluation

Run the automated memory evaluation:

```bash
python evaluation/run_evaluation.py
```

This tests:
- Basic memory storage and retrieval
- Semantic relevance of search results
- Memory corrections and updates
- Duplicate prevention
- Memory deletion
- Cross-session persistence

Results are saved to `evaluation/eval_results.json`.

---

## Deployment

### Local (recommended)

The application runs locally with `streamlit run app.py`. All data stays on your machine.

### GitHub Pages (project showcase)

A static showcase page can be hosted on GitHub Pages. The Streamlit app itself needs a Python server.

### Streamlit Community Cloud (free hosting)

See the full **[Deployment Guide](DEPLOYMENT.md)** for step-by-step instructions.

**Note**: Streamlit Cloud's free tier spins down after inactivity. Memory data may not persist across cold starts on the free tier. For reliable persistence, run the app locally or use Qdrant Cloud (free tier).

---

## Limitations

- Memory quality depends on the LLM's ability to extract facts (larger models do this better)
- Groq free tier has rate limits (~30 requests/minute)
- Switching embedding providers requires clearing existing memories (different vector dimensions)
- The HuggingFace fallback embedder requires downloading a ~100MB model on first run

---

## License

MIT
