import os
import streamlit as st
from config import (
    load_settings,
    save_settings,
    save_env_key,
    get_api_key,
    check_provider_ready,
    LLM_PROVIDER_INFO,
    DATA_DIR,
)
from conversation_store import ConversationStore

st.set_page_config(page_title="RecallAI - Settings", page_icon="🧠", layout="wide")

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --accent: #10b981;
        --accent-light: #34d399;
        --teal: #14b8a6;
        --cyan: #06b6d4;
        --surface: rgba(21,25,33,0.7);
        --border: rgba(255,255,255,0.07);
        --text-muted: #8b95a5;
        --green: #34d399;
        --amber: #f59e0b;
        --coral: #f87171;
    }

    .block-container { max-width: 920px; padding-top: 2rem; }

    /* Page header */
    .page-header {
        background: linear-gradient(135deg, rgba(16,185,129,0.1) 0%, rgba(6,182,212,0.06) 100%);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 1.5rem;
    }
    .page-header h2 {
        font-family: 'Inter', sans-serif;
        font-size: 1.4rem;
        font-weight: 600;
        margin: 0 0 4px 0;
        color: white;
    }
    .page-header p {
        color: var(--text-muted);
        font-size: 0.88rem;
        margin: 0;
    }

    /* Provider cards */
    .provider-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 12px;
        margin-bottom: 1.2rem;
    }
    .provider-card {
        background: var(--surface);
        border: 2px solid var(--border);
        border-radius: 14px;
        padding: 18px;
        cursor: pointer;
        transition: border-color 0.2s, transform 0.1s;
    }
    .provider-card:hover { transform: translateY(-2px); }
    .provider-card.selected { border-color: var(--accent); }
    .provider-card h4 {
        font-size: 1rem;
        margin: 0 0 4px 0;
        color: white;
    }
    .provider-card .cost {
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 8px;
    }
    .provider-card .cost.free { color: var(--green); }
    .provider-card .cost.paid { color: var(--amber); }
    .provider-card .desc {
        font-size: 0.78rem;
        color: var(--text-muted);
        line-height: 1.4;
    }

    /* Section cards */
    .settings-section {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 22px 24px;
        margin-bottom: 14px;
    }
    .settings-section h3 {
        font-family: 'Inter', sans-serif;
        font-size: 1rem;
        font-weight: 600;
        margin: 0 0 14px 0;
        color: white;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* Status indicator */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .status-badge.ready {
        background: rgba(52,211,153,0.15);
        color: var(--green);
    }
    .status-badge.not-ready {
        background: rgba(251,191,36,0.12);
        color: var(--amber);
    }

    /* Danger zone */
    .danger-zone {
        background: rgba(248,113,113,0.06);
        border: 1px solid rgba(248,113,113,0.2);
        border-radius: 14px;
        padding: 22px 24px;
        margin-top: 1rem;
    }
    .danger-zone h3 {
        color: var(--coral);
        font-size: 1rem;
        font-weight: 600;
        margin: 0 0 4px 0;
    }
    .danger-zone p {
        color: var(--text-muted);
        font-size: 0.82rem;
        margin: 0 0 14px 0;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] { background: transparent; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown(
    """
    <div class="page-header">
        <h2>⚙️ Settings</h2>
        <p>Configure your LLM provider, model, and generation parameters.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

settings = load_settings()

# ---------------------------------------------------------------------------
# LLM Provider Selection
# ---------------------------------------------------------------------------

st.markdown(
    '<div class="settings-section"><h3>🤖 LLM Provider</h3></div>',
    unsafe_allow_html=True,
)

providers = list(LLM_PROVIDER_INFO.keys())
current_idx = (
    providers.index(settings["llm_provider"])
    if settings["llm_provider"] in providers
    else 0
)

selected_provider = st.radio(
    "Choose your LLM provider",
    providers,
    index=current_idx,
    format_func=lambda p: f"{LLM_PROVIDER_INFO[p]['name']}  —  {LLM_PROVIDER_INFO[p]['cost']}",
    horizontal=True,
    label_visibility="collapsed",
)

info = LLM_PROVIDER_INFO[selected_provider]

# Provider status
ready, msg = check_provider_ready(selected_provider)
if ready:
    st.markdown(
        '<div class="status-badge ready">🟢 Connected and ready</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f'<div class="status-badge not-ready">🟡 {msg}</div>',
        unsafe_allow_html=True,
    )

st.caption(info["description"])

# ---------------------------------------------------------------------------
# API Keys
# ---------------------------------------------------------------------------

st.markdown(
    '<div class="settings-section"><h3>🔑 API Keys</h3></div>',
    unsafe_allow_html=True,
)

if selected_provider == "groq":
    groq_key = st.text_input(
        "Groq API Key",
        value=get_api_key("groq"),
        type="password",
        help="Get a free key at https://console.groq.com/keys",
    )
    if groq_key and groq_key != get_api_key("groq"):
        save_env_key("GROQ_API_KEY", groq_key)
        st.success("Groq API key saved.")

    openai_key_for_embed = st.text_input(
        "OpenAI API Key (optional — for premium embeddings)",
        value=get_api_key("openai"),
        type="password",
        help="Provides higher quality embeddings. Without it, a free local HuggingFace model is used.",
    )
    if openai_key_for_embed and openai_key_for_embed != get_api_key("openai"):
        save_env_key("OPENAI_API_KEY", openai_key_for_embed)
        st.success("OpenAI API key saved.")

elif selected_provider == "openai":
    openai_key = st.text_input(
        "OpenAI API Key",
        value=get_api_key("openai"),
        type="password",
        help="Get your key at https://platform.openai.com/api-keys",
    )
    if openai_key and openai_key != get_api_key("openai"):
        save_env_key("OPENAI_API_KEY", openai_key)
        st.success("OpenAI API key saved.")

elif selected_provider == "ollama":
    st.info(
        "🦙 **Ollama runs locally** — no API key needed.\n\n"
        "Make sure Ollama is running and you have pulled a model:\n"
        "```\n"
        "ollama pull llama3.2\n"
        "ollama pull nomic-embed-text\n"
        "```"
    )
    ollama_url = st.text_input(
        "Ollama Server URL",
        value=settings.get("ollama_url", "http://localhost:11434"),
    )
    settings["ollama_url"] = ollama_url

# ---------------------------------------------------------------------------
# Model & Generation
# ---------------------------------------------------------------------------

col_model, col_gen = st.columns(2)

with col_model:
    st.markdown(
        '<div class="settings-section"><h3>🎯 Model</h3></div>',
        unsafe_allow_html=True,
    )

    models = info["models"]
    model_key = f"{selected_provider}_model"
    current_model = settings.get(model_key, models[0])
    if current_model not in models:
        models = [current_model] + models

    selected_model = st.selectbox(
        "Model",
        models,
        index=models.index(current_model),
        label_visibility="collapsed",
    )
    settings[model_key] = selected_model

with col_gen:
    st.markdown(
        '<div class="settings-section"><h3>🎨 Generation</h3></div>',
        unsafe_allow_html=True,
    )

    settings["temperature"] = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.5,
        value=float(settings.get("temperature", 0.7)),
        step=0.1,
        help="Higher = more creative. Lower = more focused.",
    )

    settings["max_tokens"] = st.number_input(
        "Max tokens",
        min_value=256,
        max_value=8192,
        value=int(settings.get("max_tokens", 2000)),
        step=256,
    )

# ---------------------------------------------------------------------------
# User identity
# ---------------------------------------------------------------------------

st.markdown(
    '<div class="settings-section"><h3>👤 User Profile</h3></div>',
    unsafe_allow_html=True,
)

settings["user_id"] = st.text_input(
    "User ID",
    value=settings.get("user_id", "default_user"),
    help="Memories are stored per user. Change this to maintain separate memory profiles.",
)

# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------

settings["llm_provider"] = selected_provider

if st.button("💾 Save Settings", type="primary", use_container_width=True):
    save_settings(settings)
    st.cache_resource.clear()
    st.success("Settings saved. Services will reinitialise on the next page load.")

# ---------------------------------------------------------------------------
# Data management
# ---------------------------------------------------------------------------

st.markdown(
    """
    <div class="danger-zone">
        <h3>🗑️ Data Management</h3>
        <p>These actions cannot be undone. Proceed with caution.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2 = st.columns(2)

with col1:
    if st.button("Clear conversation history", use_container_width=True):
        cs = ConversationStore(str(DATA_DIR / "conversations.db"))
        cs.clear_all()
        if "messages" in st.session_state:
            st.session_state.messages = []
        st.success("Conversation history cleared.")

with col2:
    if st.button("Clear all memories", use_container_width=True):
        from memory_manager import MemoryManager
        from config import get_mem0_config

        try:
            mm = MemoryManager(get_mem0_config(settings))
            if mm.delete_all_memories(settings.get("user_id", "default_user")):
                st.success("All memories deleted.")
            else:
                st.error("Failed to delete memories.")
        except Exception as e:
            st.error(f"Error: {e}")

# ---------------------------------------------------------------------------
# System information
# ---------------------------------------------------------------------------
with st.expander("🔧 System Information"):
    sys_col1, sys_col2 = st.columns(2)
    with sys_col1:
        st.markdown(f"**Data directory:** `{DATA_DIR}`")
        st.markdown(f"**Provider:** {selected_provider}")
        st.markdown(f"**Model:** {selected_model}")
    with sys_col2:
        has_groq = bool(get_api_key("groq"))
        has_openai = bool(get_api_key("openai"))
        st.markdown(f"**GROQ_API_KEY:** {'🟢 Set' if has_groq else '🔴 Not set'}")
        st.markdown(f"**OPENAI_API_KEY:** {'🟢 Set' if has_openai else '🔴 Not set'}")

    if selected_provider == "groq" and not has_openai:
        st.caption(
            "Embeddings: local HuggingFace model (all-MiniLM-L6-v2). "
            "Set OPENAI_API_KEY for OpenAI embeddings instead."
        )
