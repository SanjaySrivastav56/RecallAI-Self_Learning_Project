# RecallAI — Running and Deploying the Project

(This restates what's in the repository's own `README.md` and `DEPLOYMENT.md`, organized for quick reference. No secrets are included below — only placeholder values.)

## Prerequisites

- Python 3.10 or later
- One of: a free Groq API key, an OpenAI API key, or Ollama installed locally
- Git (to clone the repository)

## 1. Clone and install

```bash
git clone https://github.com/SanjaySrivastav56/RecallAI-Self_Learning_Project.git
cd RecallAI-Self_Learning_Project

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

`requirements.txt` (actual current contents):
```
streamlit>=1.30.0
mem0ai>=2.0,<3
qdrant-client>=1.6.0
openai>=1.0.0
python-dotenv>=1.0.0
sentence-transformers>=2.0.0
groq>=0.4.0
```

## 2. Environment variables / secrets

Copy `.env.example` to `.env` and fill in at least one key:

```env
GROQ_API_KEY=gsk_your_key_here          # free, get one at console.groq.com/keys
OPENAI_API_KEY=sk-your_key_here          # optional, for higher-quality embeddings or the OpenAI provider
QDRANT_URL=                              # optional, only if using a remote Qdrant Cloud cluster
QDRANT_API_KEY=                          # optional, pairs with QDRANT_URL
PUBLIC_MODE=                             # optional, "true" forces multi-visitor isolation mode
```

Never commit a real `.env` file — it is already listed in `.gitignore`.

## 3. Database/vector-store setup

No manual setup is required for local development:
- **SQLite** (`data/conversations.db`) is created automatically on first run.
- **Qdrant** runs in local on-disk mode by default (`data/qdrant/`), created automatically. No separate server or Docker container is needed.

## 4. Run the app

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`.

## 5. How to verify it actually works

1. Open the app and check the sidebar shows a green "Connected" memory status.
2. Send a message like "My name is Alex."
3. Send: "please remember that my name is Alex."
4. Check the sidebar's memory counter increases, and a toast confirms "Memory saved: ...".
5. Start a new conversation (sidebar button) and ask "what's my name?" — the reply should use the saved memory.
6. Open the **Memory Dashboard** page and confirm the memory appears there, with working search, edit and delete.

There is also an automated evaluation script:

```bash
python evaluation/run_evaluation.py
```

**Status at the time of writing: this script exists in the repository but has not yet been executed with a real API key, so there is no `eval_results.json` file yet.** It is designed to test storage, semantic retrieval, corrections/updates, duplicate prevention, deletion, and cross-session persistence using Mem0's full automatic-extraction mode (`infer=True`), which is a different code path from the app's explicit `infer=False` save used for the live chat. Running it and reporting the real pass/fail counts is a documented next step in `LIMITATIONS_AND_IMPROVEMENTS.md`.

## 6. Deployment architecture (as actually deployed)

- **Code hosting:** GitHub — `SanjaySrivastav56/RecallAI-Self_Learning_Project`.
- **Running app:** Streamlit Community Cloud, free tier, auto-deploys on every push to `main`. Live at `https://recallai-sanjay.streamlit.app/`.
- **Static showcase page:** GitHub Pages, deployed from the `docs/` folder via a GitHub Actions workflow, at `https://sanjaysrivastav56.github.io/RecallAI-Self_Learning_Project/`. This is a separate, purely descriptive page — it does not run the chatbot itself, since GitHub Pages can only serve static files, not Python.
- **Secrets on Streamlit Cloud** are entered through the dashboard's "Secrets" panel (`PUBLIC_MODE`, `GROQ_API_KEY`, and optionally `QDRANT_URL`/`QDRANT_API_KEY`), not committed to the repository.

### Why hosted memory is not permanent

On Streamlit Community Cloud's free tier, the app can restart (after inactivity, after a redeploy, or after a manual reboot). Storing the vector database as local disk files on that host turned out to cause a specific bug: Qdrant's local storage keeps a `.lock` file, and a hard container restart (rather than a graceful shutdown) could leave that lock file stuck, breaking memory for every visitor until the lock was cleared. Because this project deliberately avoids requiring a credit card (which Qdrant Cloud's free tier asks for, even though it doesn't charge), the chosen trade-off is: use **in-memory** Qdrant storage when hosted publicly. This removes the lock bug entirely, at the cost of memories not surviving a restart. For memory that reliably lasts for months, running the app locally (with on-disk Qdrant storage) is the documented recommendation.

## 7. Updating the deployed app

```bash
git add .
git commit -m "Update feature"
git push origin main
```

Streamlit Cloud detects the push and redeploys automatically. Some code changes (ones that affect cached resources) require a manual "Reboot app" from the Streamlit Cloud dashboard to fully take effect, rather than relying on the automatic hot-reload — this was observed directly while fixing the memory-saving bug described in `STAR_METHOD_EXPLANATION.md`.
