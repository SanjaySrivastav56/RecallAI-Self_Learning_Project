# Deployment Guide — RecallAI on Streamlit Community Cloud

This guide walks through deploying RecallAI to [Streamlit Community Cloud](https://streamlit.io/cloud), a free hosting service for Streamlit applications.

---

## What You Get

- A public URL for your RecallAI app (e.g. `https://recallai.streamlit.app`)
- Free hosting, no credit card required
- Automatic deploys when you push to GitHub

## Limitations to Know First

| Concern | Detail |
|---------|--------|
| **Ephemeral storage** | Streamlit Cloud's filesystem resets on every cold start. Qdrant local data and SQLite conversations are lost when the app sleeps. |
| **Sleep after inactivity** | Free-tier apps spin down after a few days of no visitors. The next visit triggers a cold start (takes ~1 minute). |
| **Memory limit** | Free tier has ~1 GB RAM. The HuggingFace embedding model (~100 MB) plus PyTorch fits, but it is tight. |
| **No Ollama** | Ollama requires a local GPU server, so it cannot run on Streamlit Cloud. Use Groq or OpenAI instead. |
| **Single user** | Anyone who visits your URL shares the same memory store. This is fine for a portfolio demo, not for multi-user production. |

For persistent memories that survive cold starts, see the "Persistent Storage Options" section at the end.

---

## Step 1 — Prepare the Repository

RecallAI is already structured for Streamlit Cloud. Confirm these files exist in your GitHub repository:

```
RecallAI-Self_Learning_Project/
├── app.py                  # Streamlit entry point
├── requirements.txt        # Dependencies
├── .streamlit/
│   └── config.toml         # Theme settings
├── pages/
│   ├── 1_Memory_Dashboard.py
│   └── 2_Settings.py
├── config.py
├── chat_engine.py
├── memory_manager.py
└── conversation_store.py
```

The `data/` folder and `.env` file are gitignored — that is correct. Streamlit Cloud creates `data/` at runtime and reads secrets from its own dashboard.

---

## Step 2 — Get a Groq API Key

If you do not have one already:

1. Go to [console.groq.com/keys](https://console.groq.com/keys)
2. Create a free account
3. Click **Create API Key**
4. Copy the key (starts with `gsk_`)

Groq is the recommended provider for Streamlit Cloud because it is free and requires no local resources.

---

## Step 3 — Deploy on Streamlit Community Cloud

### 3a. Sign in to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **Sign in with GitHub**
3. Authorise Streamlit to access your GitHub repositories

### 3b. Create a New App

1. Click **New app**
2. Fill in:
   - **Repository**: `SanjaySrivastav56/RecallAI-Self_Learning_Project`
   - **Branch**: `main`
   - **Main file path**: `app.py`
3. Optionally set a custom subdomain under **Advanced settings** (e.g. `recallai`)

### 3c. Add Secrets

Before clicking Deploy, click **Advanced settings** and find the **Secrets** section. Paste:

```toml
GROQ_API_KEY = "gsk_your_actual_key_here"
```

If you also have an OpenAI key (for higher quality embeddings):

```toml
GROQ_API_KEY = "gsk_your_actual_key_here"
OPENAI_API_KEY = "sk-your_actual_key_here"
```

These are equivalent to your local `.env` file. The app reads them through `st.secrets`.

### 3d. Deploy

Click **Deploy**. Streamlit Cloud will:

1. Clone your repository
2. Install packages from `requirements.txt` (~2-3 minutes on first deploy)
3. Start the app

Your app will be live at:
```
https://your-subdomain.streamlit.app
```

---

## Step 4 — Verify

1. Open the URL and check that the chat interface loads
2. Send a message like "My name is Alex and I work in data science"
3. Send a follow-up: "What do you know about me?"
4. The assistant should recall your name and role
5. Check the Memory Dashboard page to see stored memories

---

## Managing the Deployment

### Updating the App

Push changes to the `main` branch on GitHub. Streamlit Cloud detects the commit and redeploys automatically within a minute.

```bash
git add .
git commit -m "Update feature"
git push origin main
```

### Editing Secrets

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Find your app and click the three-dot menu → **Settings**
3. Go to the **Secrets** tab
4. Edit and save — the app reboots automatically

### Rebooting the App

From the Streamlit Cloud dashboard, click the three-dot menu → **Reboot app**.

### Deleting the App

Three-dot menu → **Delete app**. This removes the deployment but not your GitHub repository.

---

## Persistent Storage Options

By default, RecallAI uses local Qdrant (files on disk) and SQLite. On Streamlit Cloud these reset on every cold start, so memories are lost when the app sleeps.

If you want memories to survive restarts, replace the local Qdrant path with a hosted vector database:

### Option A — Qdrant Cloud (recommended)

Qdrant offers a free tier (1 GB storage, 1 cluster).

1. Sign up at [cloud.qdrant.io](https://cloud.qdrant.io)
2. Create a free cluster
3. Note the **URL** (e.g. `https://abc123.us-east4-0.gcp.cloud.qdrant.io`) and **API key**
4. Add to your Streamlit Cloud secrets:

```toml
GROQ_API_KEY = "gsk_..."
QDRANT_URL = "https://abc123.us-east4-0.gcp.cloud.qdrant.io"
QDRANT_API_KEY = "your_qdrant_api_key"
```

5. Update the `get_mem0_config()` function in `config.py` to use the cloud URL:

```python
# Replace the local path config:
"vector_store": {
    "provider": "qdrant",
    "config": {
        "collection_name": "recallai_memories",
        "url": _get_secret("QDRANT_URL"),
        "api_key": _get_secret("QDRANT_API_KEY"),
        "embedding_model_dims": embed_dims,
    },
},
```

This way memories persist in Qdrant Cloud even when Streamlit Cloud sleeps.

### Option B — Run Locally

For full persistence with zero cost, run the app on your own machine:

```bash
cd RecallAI-Self_Learning_Project
.\venv\Scripts\Activate.ps1
streamlit run app.py
```

All data stays in the `data/` folder on your disk.

---

## Troubleshooting

### App crashes on deploy

Check the logs in the Streamlit Cloud dashboard (three-dot menu → **Manage app** → **Logs**).

Common causes:
- **Missing API key**: Make sure `GROQ_API_KEY` is set in Secrets
- **Memory limit**: The HuggingFace model download may exceed RAM on the first cold start. If this happens, add `OPENAI_API_KEY` to use OpenAI embeddings (lighter, but costs ~$0.001 per session)

### "No module named X" error

Your `requirements.txt` must list all dependencies. The current file includes everything needed:

```
streamlit>=1.30.0
mem0ai>=0.1.0
qdrant-client>=1.6.0
openai>=1.0.0
python-dotenv>=1.0.0
sentence-transformers>=2.0.0
groq>=0.4.0
```

### App sleeps and loses memories

This is expected on the free tier. See "Persistent Storage Options" above for solutions.

### Slow first load

The first visit after a cold start takes 1-2 minutes while dependencies install and the embedding model downloads. Subsequent visits are fast.

---

## Cost Summary

| Component | Cost |
|-----------|------|
| Streamlit Community Cloud | Free |
| Groq API | Free (rate-limited) |
| Qdrant Cloud (optional) | Free tier: 1 GB |
| OpenAI embeddings (optional) | ~$0.001 per session |
| **Total** | **Free** (or near-free with OpenAI embeddings) |
