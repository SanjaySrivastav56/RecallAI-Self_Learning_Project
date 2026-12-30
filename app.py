import streamlit as st
import uuid
import logging
from config import (
    load_settings,
    get_mem0_config,
    get_chat_config,
    check_provider_ready,
    DATA_DIR,
)
from memory_manager import MemoryManager
from chat_engine import ChatEngine
from conversation_store import ConversationStore

logging.basicConfig(level=logging.WARNING)

st.set_page_config(page_title="RecallAI", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
    <style>
    .block-container { max-width: 900px; }
    div[data-testid="stSidebarContent"] { padding-top: 1rem; }
    .memory-count {
        background: #667eea; color: white;
        padding: 2px 10px; border-radius: 12px;
        font-size: 0.85em; display: inline-block;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Initialise services (cached so they survive reruns)
# ---------------------------------------------------------------------------

@st.cache_resource
def _init_memory_manager(_config_key):
    settings = load_settings()
    return MemoryManager(get_mem0_config(settings))


@st.cache_resource
def _init_chat_engine(_config_key):
    settings = load_settings()
    cfg = get_chat_config(settings)
    return ChatEngine(**cfg)


@st.cache_resource
def _init_conversation_store():
    return ConversationStore(str(DATA_DIR / "conversations.db"))


def _config_fingerprint():
    s = load_settings()
    return f"{s['llm_provider']}_{s.get('groq_model','')}_{s.get('openai_model','')}_{s.get('ollama_model','')}"


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

settings = load_settings()
provider = settings["llm_provider"]
user_id = settings.get("user_id", "default_user")

# Check provider readiness
ready, ready_msg = check_provider_ready(provider)
if not ready:
    st.warning(f"Provider **{provider}** is not configured. {ready_msg}")
    st.info("Go to the **Settings** page to configure your LLM provider.")
    st.stop()

# Initialise services
fingerprint = _config_fingerprint()
try:
    mm = _init_memory_manager(fingerprint)
    ce = _init_chat_engine(fingerprint)
except Exception as e:
    st.error(f"Failed to start services: {e}")
    st.info("Check your API keys and provider settings.")
    st.stop()

cs = _init_conversation_store()


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("RecallAI")
    st.caption("Self-Learning AI Assistant")

    if st.button("New Chat", use_container_width=True, type="primary"):
        if st.session_state.messages:
            cs.save_conversation(
                st.session_state.conversation_id, st.session_state.messages
            )
        st.session_state.conversation_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

    # Stats row
    col1, col2 = st.columns(2)
    with col1:
        if mm.available:
            mem_count = len(mm.get_all_memories(user_id))
            st.metric("Memories", mem_count)
        else:
            st.metric("Memories", "N/A")
    with col2:
        st.metric("Provider", provider.capitalize())

    st.divider()
    st.subheader("Recent Chats")

    conversations = cs.get_conversations(limit=15)
    if not conversations:
        st.caption("No past conversations yet.")
    for conv in conversations:
        if st.button(
            conv["title"][:35],
            key=f"conv_{conv['id']}",
            use_container_width=True,
        ):
            if st.session_state.messages:
                cs.save_conversation(
                    st.session_state.conversation_id, st.session_state.messages
                )
            st.session_state.conversation_id = conv["id"]
            st.session_state.messages = cs.get_messages(conv["id"])
            st.rerun()


# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------

st.header("Chat")

if not mm.available:
    st.warning(
        "Memory service is unavailable. Chat will work, but nothing will be remembered. "
        f"Error: {getattr(mm, 'init_error', 'unknown')}"
    )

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

    # Store the exchange in memory (runs in background via Mem0)
    mm.add_memory(
        [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": response},
        ],
        user_id=user_id,
    )

    # Persist conversation
    cs.save_conversation(
        st.session_state.conversation_id, st.session_state.messages
    )
