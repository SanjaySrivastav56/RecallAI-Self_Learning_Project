import streamlit as st
from config import load_settings, get_mem0_config, DATA_DIR
from memory_manager import MemoryManager

st.set_page_config(page_title="RecallAI - Memories", layout="wide")

st.markdown(
    "<style>.block-container { max-width: 900px; }</style>",
    unsafe_allow_html=True,
)


def _config_fingerprint():
    s = load_settings()
    return f"{s['llm_provider']}_{s.get('groq_model','')}_{s.get('openai_model','')}_{s.get('ollama_model','')}"


@st.cache_resource
def _init_memory_manager(_key):
    settings = load_settings()
    return MemoryManager(get_mem0_config(settings))


settings = load_settings()
user_id = settings.get("user_id", "default_user")

try:
    mm = _init_memory_manager(_config_fingerprint())
except Exception as e:
    st.error(f"Could not connect to the memory service: {e}")
    st.stop()

if not mm.available:
    st.error(
        "Memory service is unavailable. Check your provider configuration in Settings."
    )
    st.stop()

st.header("Memory Dashboard")
st.caption("View, search, edit and delete stored memories.")

# ------------------------------------------------------------------
# Search
# ------------------------------------------------------------------
search_query = st.text_input("Search memories", placeholder="e.g. hobbies, preferences, goals...")

if search_query:
    results = mm.search_memories(search_query, user_id=user_id, limit=10)
else:
    results = mm.get_all_memories(user_id)

# ------------------------------------------------------------------
# Stats
# ------------------------------------------------------------------
all_memories = mm.get_all_memories(user_id)
col1, col2 = st.columns(2)
col1.metric("Total Memories", len(all_memories))
col2.metric("Search Results", len(results) if search_query else "-")

st.divider()

# ------------------------------------------------------------------
# Memory list
# ------------------------------------------------------------------
if not results:
    if search_query:
        st.info("No memories matched your search.")
    else:
        st.info(
            "No memories stored yet. Start chatting and RecallAI will remember useful information automatically."
        )
else:
    for i, mem in enumerate(results):
        mem_id = mem.get("id", f"mem_{i}")
        mem_text = mem.get("memory", str(mem))
        created = mem.get("created_at", "")
        score = mem.get("score")

        with st.container(border=True):
            col_text, col_actions = st.columns([4, 1])

            with col_text:
                st.markdown(f"**{mem_text}**")
                meta_parts = []
                if created:
                    meta_parts.append(f"Created: {created[:19]}")
                if score is not None:
                    meta_parts.append(f"Relevance: {score:.2f}")
                if mem.get("categories"):
                    meta_parts.append(f"Categories: {', '.join(mem['categories'])}")
                if meta_parts:
                    st.caption(" | ".join(meta_parts))

            with col_actions:
                # Edit
                edit_key = f"edit_{mem_id}"
                if st.button("Edit", key=f"btn_edit_{mem_id}", use_container_width=True):
                    st.session_state[edit_key] = True

                # Delete
                if st.button("Delete", key=f"btn_del_{mem_id}", use_container_width=True):
                    if mm.delete_memory(mem_id):
                        st.success("Memory deleted.")
                        st.rerun()
                    else:
                        st.error("Failed to delete.")

            # Inline edit form
            if st.session_state.get(edit_key):
                new_text = st.text_area(
                    "Edit memory",
                    value=mem_text,
                    key=f"ta_{mem_id}",
                )
                ec1, ec2 = st.columns(2)
                with ec1:
                    if st.button("Save", key=f"save_{mem_id}", use_container_width=True):
                        if mm.update_memory(mem_id, new_text):
                            st.session_state[edit_key] = False
                            st.success("Memory updated.")
                            st.rerun()
                        else:
                            st.error("Failed to update.")
                with ec2:
                    if st.button("Cancel", key=f"cancel_{mem_id}", use_container_width=True):
                        st.session_state[edit_key] = False
                        st.rerun()

# ------------------------------------------------------------------
# History viewer
# ------------------------------------------------------------------
st.divider()
with st.expander("View memory change history"):
    mem_id_input = st.text_input("Enter a memory ID to see its history")
    if mem_id_input:
        history = mm.get_memory_history(mem_id_input)
        if history:
            for entry in history:
                st.json(entry)
        else:
            st.info("No history found for this ID.")
