import hashlib
import json
import uuid

import streamlit as st

from config import DATA_DIR, get_mem0_config, is_public_mode, load_settings
from conversation_store import ConversationStore
from memory_manager import MemoryManager

MIN_CODE_LENGTH = 8


# Shared by every page: local Qdrant allows only one client per folder.
@st.cache_resource
def _memory_manager(config_json):
    return MemoryManager(json.loads(config_json))


def get_memory_manager():
    config = get_mem0_config(load_settings())
    return _memory_manager(json.dumps(config, sort_keys=True))


@st.cache_resource
def get_conversation_store():
    return ConversationStore(str(DATA_DIR / "conversations.db"))


def current_user_id():
    if not is_public_mode():
        return load_settings().get("user_id", "default_user")

    code = st.session_state.get("memory_code", "")
    if len(code) >= MIN_CODE_LENGTH:
        return "code_" + hashlib.sha256(code.encode()).hexdigest()[:32]

    if "guest_id" not in st.session_state:
        st.session_state.guest_id = "guest_" + uuid.uuid4().hex
    return st.session_state.guest_id


def render_memory_code_input():
    if not is_public_mode():
        return
    # Widget state is dropped on page switches, so keep a separate copy.
    typed = st.text_input(
        "Private memory code (optional)",
        value=st.session_state.get("memory_code", ""),
        type="password",
        help=(
            f"Use the same code (at least {MIN_CODE_LENGTH} characters) to get your "
            "memories back later or on another device. Anyone who knows it can read "
            "them, so make it long and do not reuse a password."
        ),
    ).strip()
    if typed != st.session_state.get("memory_code", ""):
        st.session_state.memory_code = typed
        st.session_state.messages = []
        st.session_state.conversation_id = str(uuid.uuid4())
        st.rerun()
    if typed and len(typed) < MIN_CODE_LENGTH:
        st.caption(f"Too short: use at least {MIN_CODE_LENGTH} characters.")


def render_data_management():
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
            get_conversation_store().clear_all(current_user_id())
            st.session_state.messages = []
            st.success("Conversation history cleared.")

    with col2:
        if st.button("Clear all memories", use_container_width=True):
            mm = get_memory_manager()
            if mm.delete_all_memories(current_user_id()):
                st.success("All memories deleted.")
            else:
                st.error("Failed to delete memories.")
