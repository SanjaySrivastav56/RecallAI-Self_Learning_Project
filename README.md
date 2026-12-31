# RecallAI - Self-Learning Personal AI Assistant

Most chatbots forget everything the moment you close the tab. Ask them your name twice in two different sessions and you'll get a blank stare the second time. RecallAI is my attempt at fixing that for a personal AI assistant: it remembers facts you tell it to remember, and brings them back up later when they're relevant, instead of starting from zero every conversation.

This isn't a wrapper around ChatGPT that fakes memory with a long prompt. It actually stores facts in a vector database, searches them by meaning (not just keywords), and only keeps what matters.

**Live demo:** https://recallai-sanjay.streamlit.app/
Open it, chat with it, and when you want it to remember something, just say "remember this" or "save this." It works from a laptop or a phone, nothing to install.

Project showcase page: https://sanjaysrivastav56.github.io/RecallAI-Self_Learning_Project/

---

## Why I built this

I wanted to understand how long-term memory actually works in AI applications, beyond just stuffing chat history into a prompt. The idea came from a YouTube tutorial on building memory-based assistants, and I took it further by building my own version: a working Streamlit app, a public GitHub repo, and an app anyone can try online for free.

---

## Screenshots

| Chat Interface | Settings |
|:-:|:-:|
| ![Chat Page](screenshots/chat_page.jpg) | ![Settings Page](screenshots/settings_page.jpg) |

| Settings - Model and Data Management |
|:-:|
| ![Settings Bottom](screenshots/settings_bottom.jpg) |

---

## What it actually does

- Remembers facts, preferences, and corrections across separate conversations, not just within one chat
- Searches memories by meaning, so asking "what do I like to eat" can match something you said as "I enjoy pizza"
- Does not save every single message. It only stores something when you explicitly ask it to, so there's no pile of junk memories
- Updates a memory instead of duplicating it when you correct something you said earlier
- Has a dashboard where you can see every stored memory, search it, edit it, or delete it
- Keeps conversation history so you can come back to an earlier chat
- Lets you wipe your data (chats or memories) at any time
- Works with three different LLM providers: Groq (free), OpenAI (paid), or Ollama (runs fully on your own machine, no internet needed)

---

## How it's put together

```
User types a message
        |
        v
  Streamlit app (app.py)  <-->  Conversation history (SQLite)
        |
        v
  Chat engine  <-->  LLM provider (Groq / OpenAI / Ollama)
        |
        v
  Memory manager  <-->  Mem0 library  <-->  Qdrant (vector database)
```

Step by step, when you send a message:

1. The app first checks Qdrant for any memories related to what you just said.
2. Those memories, plus your recent chat history, get added to the prompt sent to the LLM.
3. The LLM replies using that context, so the answer can reference things you told it before.
4. If your message had something like "remember this," Mem0 reads the exchange, pulls out the actual fact, and either stores it as new or updates an existing memory if it's a correction.

That last part is deliberate. Early on, I had it try to extract a memory from every single message, and it both wasted API calls and occasionally hit Groq's free-tier rate limit. Now it only runs that extraction step when you ask for it.

### Why these particular tools

| Part | Tool | Reason I picked it |
|---|---|---|
| Frontend | Streamlit | Lets me build a working UI in Python without writing separate frontend code |
| Memory handling | Mem0 | Takes care of extracting facts, checking for duplicates, and updating old memories, so I didn't have to write that logic myself |
| Vector storage | Qdrant (local mode) | Fast similarity search, and it runs as a plain folder on disk, no separate server or Docker container needed |
| LLM | Groq / OpenAI / Ollama | Groq is free and fast for testing, OpenAI is higher quality but costs money, Ollama runs fully offline on your own computer |
| Embeddings | OpenAI or HuggingFace or Ollama | Turns text into number vectors so the app can compare meaning, not just matching words |
| Conversation storage | SQLite | A single file on disk, no database server to set up |

---

## Running it on your own machine

### What you need first

- Python 3.10 or newer
- One of: a free Groq API key, an OpenAI API key, or Ollama installed locally

### 1. Get the code and install dependencies

```bash
git clone https://github.com/SanjaySrivastav56/RecallAI-Self_Learning_Project.git
cd RecallAI-Self_Learning_Project

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

(On macOS or Linux, activate the virtual environment with `source venv/bin/activate` instead.)

### 2. Add your API key

```bash
copy .env.example .env
```

Open the new `.env` file and fill in at least one key:

```env
GROQ_API_KEY=gsk_your_key_here
```

Groq's key is free, you can grab one at console.groq.com/keys.

### 3. Start the app

```bash
streamlit run app.py
```

It opens at `http://localhost:8501`. Start typing and it works right away.

---

## Choosing an LLM provider

**Groq** - free tier, fast, good enough for most testing. This is what the live demo uses. Rate-limited, so heavy use can occasionally hit a wait.

**OpenAI** - costs roughly a cent or two per conversation, but gives noticeably better quality responses. Needs an OpenAI API key.

**Ollama** - completely free and runs on your own hardware, no data ever leaves your computer. Needs Ollama installed and a model pulled first:

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

---

## How the memory side of things actually works

This is the part I learned the most from, so I'll explain it plainly instead of just listing library names.

**Mem0** sits between the app and the database. When the app tells Mem0 "here's a message, figure out if there's anything worth remembering," Mem0 sends that message to the LLM with its own instructions, asking it to pull out any fact (like "the user's name is Sanjay" or "the user likes hiking"). It then checks whether that fact already exists in some form, and if it does, it updates it instead of creating a second copy. If it doesn't, it saves it as new. This is why you don't end up with the same fact stored five times.

**Qdrant** is where those facts actually live, but not as plain text. Each memory gets converted into a long list of numbers (a vector) that represents its meaning. When you ask a question later, your question also gets converted into a vector, and Qdrant finds which stored memories are mathematically closest to it. That's how it can match "what's my favourite food" to a memory saved as "I enjoy pizza," even though the words don't overlap.

**Embeddings** are what makes that number conversion possible. Sentences with similar meaning end up with similar vectors; unrelated sentences end up far apart. This project uses either OpenAI's embedding model (if you have that key) or a free local model from HuggingFace, so it doesn't strictly need any paid service to work.

In this project, Qdrant runs locally, meaning it's just a folder on disk (`data/qdrant/`), not a separate server you have to manage. That keeps setup simple, but it does mean the data lives wherever that folder lives (more on this in Limitations below).

---

## What's in the project folder

```
RecallAI-Self_Learning_Project/
├── app.py                      Main chat page
├── chat_engine.py               Talks to the LLM and builds the prompt with memories
├── memory_manager.py            Wraps Mem0 so the rest of the app doesn't deal with it directly
├── conversation_store.py        Saves chat history to SQLite
├── config.py                    Reads settings and API keys, builds provider configs
├── requirements.txt
├── .env.example
├── pages/
│   ├── 1_Memory_Dashboard.py    View, search, edit, delete memories
│   └── 2_Settings.py            Switch provider, change model, manage data
├── evaluation/
│   ├── eval_dataset.json        Test cases used to check memory behaviour
│   └── run_evaluation.py
└── data/                        Created automatically, not checked into git
    ├── qdrant/                  Stored memory vectors
    ├── conversations.db         Chat history
    └── settings.json
```

---

## Testing whether the memory actually works

I didn't want to just claim it remembers things without checking, so there's a small evaluation script:

```bash
python evaluation/run_evaluation.py
```

It runs through a set of scenarios and checks:
- does it actually recall something you told it earlier
- does it fetch the right memory for a related but differently-worded question
- does it correctly update a memory when you give corrected information
- does it avoid saving the same fact twice
- does it properly delete a memory when asked
- does it still have the memory after the app restarts

Results get written to `evaluation/eval_results.json`, so the numbers in there are from an actual run, not made up.

---

## Where it's hosted

**Local** is the most reliable option if you want memories to genuinely last for months. Everything stays on your own disk.

**Streamlit Community Cloud** hosts the live demo link above, for free. The honest trade-off: free hosting like this can go to sleep after a period of no visitors, and when it restarts, anything stored only in local Qdrant storage can be lost. I'm using this free tier deliberately, since adding permanent cloud storage (Qdrant Cloud) requires a card for verification, which I chose to skip for now. Setup steps for deploying it yourself are in [DEPLOYMENT.md](DEPLOYMENT.md).

**GitHub Pages** hosts only the static showcase page, not the actual chatbot (a plain web page can't run Python).

---

## Honest limitations

- How good the memory extraction is depends on the LLM. Smaller/free models occasionally miss a fact a bigger model would have caught.
- Groq's free tier has a request-rate limit, so very fast back-to-back messages can occasionally get throttled.
- If you switch between embedding providers (say, from the free local one to OpenAI's), old memories won't be compatible, because they're stored as different-sized vectors. You'd need to clear them.
- The free local embedding model downloads about 100MB the first time the app starts, which adds a short delay on first run.
- On the free online hosting, long-term memory isn't guaranteed to survive indefinitely between restarts. For reliable memory that lasts, run it locally.

---

## License

MIT
