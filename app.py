import streamlit as st
import uuid
import logging
from datetime import datetime
from config import (
    load_settings,
    get_chat_config,
    check_provider_ready,
    LLM_PROVIDER_INFO,
)
from chat_engine import ChatEngine
from services import (
    current_user_id,
    get_conversation_store,
    get_memory_manager,
    render_memory_code_input,
)

logging.basicConfig(level=logging.WARNING)

st.set_page_config(
    page_title="RecallAI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for a polished, unique design
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --accent: #10b981;
        --accent-light: #34d399;
        --accent-glow: rgba(16,185,129,0.3);
        --teal: #14b8a6;
        --cyan: #06b6d4;
        --surface: rgba(21,25,33,0.7);
        --surface-solid: #151921;
        --border: rgba(255,255,255,0.07);
        --text-muted: #8b95a5;
        --green: #34d399;
        --amber: #f59e0b;
    }

    .block-container { max-width: 920px; padding-top: 2rem; }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c0f14 0%, #131720 100%);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding-top: 0;
    }

    /* Brand header in sidebar */
    .sidebar-brand {
        background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
        margin: -1rem -1rem 1.2rem -1rem;
        padding: 1.5rem 1.2rem;
        border-radius: 0 0 16px 16px;
    }
    .sidebar-brand h1 {
        color: white;
        font-family: 'Inter', sans-serif;
        font-size: 1.7rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .sidebar-brand p {
        color: rgba(255,255,255,0.75);
        font-size: 0.82rem;
        margin: 4px 0 0 0;
    }

    /* Stat cards */
    .stat-row {
        display: flex;
        gap: 10px;
        margin-bottom: 1rem;
    }
    .stat-card {
        flex: 1;
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 12px 14px;
        text-align: center;
    }
    .stat-card .stat-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--accent);
    }
    .stat-card .stat-label {
        font-size: 0.72rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 2px;
    }
    .stat-card.green .stat-value { color: var(--green); }

    /* Chat header */
    .chat-header {
        background: linear-gradient(135deg, rgba(16,185,129,0.1) 0%, rgba(6,182,212,0.06) 100%);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 1.5rem;
    }
    .chat-header h2 {
        font-family: 'Inter', sans-serif;
        font-size: 1.4rem;
        font-weight: 600;
        margin: 0 0 4px 0;
        color: white;
    }
    .chat-header p {
        color: var(--text-muted);
        font-size: 0.88rem;
        margin: 0;
    }
    .memory-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(52,211,153,0.15);
        color: var(--green);
        padding: 3px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 500;
        margin-top: 10px;
    }
    .memory-badge.inactive {
        background: rgba(251,191,36,0.12);
        color: var(--amber);
    }

    /* Conversation list items */
    .conv-item {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 12px;
        border-radius: 10px;
        background: var(--surface);
        border: 1px solid var(--border);
        margin-bottom: 6px;
        transition: border-color 0.2s;
        cursor: pointer;
    }
    .conv-item:hover { border-color: var(--accent); }
    .conv-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--accent);
        flex-shrink: 0;
    }
    .conv-title {
        font-size: 0.82rem;
        color: var(--text-muted);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    /* Warning / info boxes */
    .setup-box {
        background: linear-gradient(135deg, rgba(251,191,36,0.1) 0%, rgba(251,191,36,0.03) 100%);
        border: 1px solid rgba(251,191,36,0.25);
        border-radius: 14px;
        padding: 24px 28px;
        margin: 2rem 0;
    }
    .setup-box h3 {
        color: var(--amber);
        font-size: 1.1rem;
        margin: 0 0 8px 0;
    }
    .setup-box p {
        color: var(--text-muted);
        font-size: 0.9rem;
        margin: 0;
        line-height: 1.6;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        border-radius: 14px;
        border: 1px solid var(--border);
        margin-bottom: 8px;
    }

    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] { background: transparent; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Initialise services (cached so they survive reruns)
# ---------------------------------------------------------------------------

@st.cache_resource
def _init_chat_engine(_config_key):
    settings = load_settings()
    cfg = get_chat_config(settings)
    return ChatEngine(**cfg)


def _config_fingerprint():
    s = load_settings()
    return f"{s['llm_provider']}_{s.get('groq_model','')}_{s.get('openai_model','')}_{s.get('ollama_model','')}"


MEMORY_TRIGGERS = (
    "remember", "save this", "save that", "save it", "don't forget",
    "dont forget", "keep this in mind", "note this down", "memorize",
)


def _wants_memory_save(text):
    lowered = text.lower()
    return any(trigger in lowered for trigger in MEMORY_TRIGGERS)


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_memory_count" not in st.session_state:
    st.session_state.last_memory_count = 0

settings = load_settings()
provider = settings["llm_provider"]
user_id = current_user_id()


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <h1>🧠 RecallAI</h1>
            <p>Self-Learning AI Assistant</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("✨ New Conversation", use_container_width=True, type="primary"):
        if st.session_state.messages:
            cs_temp = get_conversation_store()
            cs_temp.save_conversation(
                st.session_state.conversation_id, st.session_state.messages, user_id
            )
        st.session_state.conversation_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

    render_memory_code_input()

    # Provider readiness check (we do this early to show stats)
    ready, ready_msg = check_provider_ready(provider)

    # Stat cards
    provider_info = LLM_PROVIDER_INFO.get(provider, {})
    provider_name = provider_info.get("name", provider)

    if ready:
        try:
            mm = get_memory_manager()
            mem_count = len(mm.get_all_memories(user_id)) if mm.available else 0
            st.session_state.last_memory_count = mem_count
        except Exception:
            mem_count = 0
    else:
        mem_count = 0

    st.markdown(
        f"""
        <div class="stat-row">
            <div class="stat-card">
                <div class="stat-value">{mem_count}</div>
                <div class="stat-label">Memories</div>
            </div>
            <div class="stat-card green">
                <div class="stat-value">{provider_name}</div>
                <div class="stat-label">Provider</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Recent Conversations")

    cs = get_conversation_store()
    conversations = cs.get_conversations(user_id, limit=15)
    if not conversations:
        st.caption("No past conversations yet.")
    for conv in conversations:
        title_display = conv["title"][:40]
        if st.button(
            f"💬 {title_display}",
            key=f"conv_{conv['id']}",
            use_container_width=True,
        ):
            if st.session_state.messages:
                cs.save_conversation(
                    st.session_state.conversation_id, st.session_state.messages, user_id
                )
            st.session_state.conversation_id = conv["id"]
            st.session_state.messages = cs.get_messages(conv["id"])
            st.rerun()


# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------

# Check provider readiness
if not ready:
    st.markdown(
        f"""
        <div class="setup-box">
            <h3>⚙️ Setup Required</h3>
            <p>
                Provider <strong>{provider_name}</strong> is not configured yet.<br>
                {ready_msg}<br><br>
                Go to the <strong>Settings</strong> page in the sidebar to add your API key.
                <br>Groq is free — get a key at
                <a href="https://console.groq.com/keys" target="_blank" style="color: var(--amber);">console.groq.com/keys</a>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Initialise services
fingerprint = _config_fingerprint()
try:
    mm = get_memory_manager()
    ce = _init_chat_engine(fingerprint)
except Exception as e:
    st.error(f"Failed to start services: {e}")
    st.info("Check your API keys and provider settings.")
    st.stop()

# Chat header
mem_status = "active" if mm.available else "inactive"
mem_label = f"{mem_count} memories stored" if mm.available else "Memory unavailable"
mem_class = "" if mm.available else " inactive"

st.markdown(
    f"""
    <div class="chat-header">
        <h2>💬 Chat with RecallAI</h2>
        <p>Ask me anything. Say "remember this" or "save this" when you want me to store something long-term.</p>
        <div class="memory-badge{mem_class}">
            {"🟢" if mm.available else "🟡"} {mem_label}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not mm.available:
    st.warning(
        "Memory service is unavailable. Chat will work, but nothing will be remembered. "
        f"Error: {getattr(mm, 'init_error', 'unknown')}"
    )

if "memory_notice" in st.session_state:
    st.toast(st.session_state.pop("memory_notice"))

# Render existing messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("Type your message..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Retrieve relevant memories
    memories = mm.search_memories(prompt, user_id=user_id)

    # Stream the response
    with st.chat_message("assistant"):
        response = st.write_stream(
            ce.generate_response_stream(
                prompt,
                memories=memories,
                conversation_history=st.session_state.messages[:-1],
            )
        )

    st.session_state.messages.append({"role": "assistant", "content": response})

    # Only save a memory when the user explicitly asked for it (e.g.
    # "remember this"). We also skip Mem0's LLM-based fact extraction here
    # (infer=False): its built-in extraction prompt alone is around 8,000
    # tokens, which is bigger than Groq's free-tier per-minute token limit
    # and makes every save fail. Storing the message directly costs no LLM
    # call at all, so it can't hit that limit.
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
        st.session_state.memory_notice = "Memory saved: " + "; ".join(
            c.get("memory", "") for c in changes
        )

    # Persist conversation
    cs.save_conversation(
        st.session_state.conversation_id, st.session_state.messages, user_id
    )
    if changes:
        st.rerun()
