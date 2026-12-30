import streamlit as st
from config import load_settings, get_mem0_config
from memory_manager import MemoryManager

st.set_page_config(page_title="RecallAI - Memories", page_icon="🧠", layout="wide")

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

    /* Stats strip */
    .stats-strip {
        display: flex;
        gap: 12px;
        margin-bottom: 1.2rem;
    }
    .stats-pill {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 24px;
        padding: 8px 20px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .stats-pill .sp-val {
        font-size: 1.1rem;
        font-weight: 700;
        color: var(--accent-light);
    }
    .stats-pill .sp-label {
        font-size: 0.78rem;
        color: var(--text-muted);
    }
    .stats-pill.green .sp-val { color: var(--green); }

    /* Memory card */
    .mem-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 10px;
        transition: border-color 0.2s;
    }
    .mem-card:hover { border-color: var(--accent); }
    .mem-text {
        font-size: 0.95rem;
        color: white;
        line-height: 1.5;
        margin-bottom: 8px;
    }
    .mem-meta {
        font-size: 0.75rem;
        color: var(--text-muted);
        display: flex;
        gap: 16px;
        flex-wrap: wrap;
    }
    .mem-meta span {
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    .relevance-bar {
        display: inline-block;
        height: 4px;
        border-radius: 2px;
        background: var(--accent);
        vertical-align: middle;
    }

    /* Empty state */
    .empty-state {
        text-align: center;
        padding: 60px 20px;
        color: var(--text-muted);
    }
    .empty-state .icon { font-size: 3rem; margin-bottom: 12px; }
    .empty-state h3 { color: white; font-size: 1.1rem; margin-bottom: 8px; }
    .empty-state p { font-size: 0.88rem; }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] { background: transparent; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown(
    """
    <div class="page-header">
        <h2>📊 Memory Dashboard</h2>
        <p>View, search, edit and delete everything RecallAI remembers about you.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
search_query = st.text_input(
    "🔍 Search memories",
    placeholder="Search by topic, keyword, or meaning...",
    label_visibility="collapsed",
)

if search_query:
    results = mm.search_memories(search_query, user_id=user_id, limit=20)
else:
    results = mm.get_all_memories(user_id)

# ---------------------------------------------------------------------------
# Stats strip
# ---------------------------------------------------------------------------
all_memories = mm.get_all_memories(user_id)
total_count = len(all_memories)
result_count = len(results) if search_query else total_count

st.markdown(
    f"""
    <div class="stats-strip">
        <div class="stats-pill">
            <span class="sp-val">{total_count}</span>
            <span class="sp-label">Total memories</span>
        </div>
        {"<div class='stats-pill green'><span class='sp-val'>" + str(result_count) + "</span><span class='sp-label'>Search results</span></div>" if search_query else ""}
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Memory list
# ---------------------------------------------------------------------------
if not results:
    if search_query:
        st.markdown(
            """
            <div class="empty-state">
                <div class="icon">🔍</div>
                <h3>No matches</h3>
                <p>No memories matched your search. Try different keywords or a broader query.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="empty-state">
                <div class="icon">🧠</div>
                <h3>No memories yet</h3>
                <p>Start chatting with RecallAI and it will automatically remember<br>
                useful facts, preferences, and information about you.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    for i, mem in enumerate(results):
        mem_id = mem.get("id", f"mem_{i}")
        mem_text = mem.get("memory", str(mem))
        created = mem.get("created_at", "")
        score = mem.get("score")

        # Build metadata line
        meta_parts = []
        if created:
            meta_parts.append(f"<span>📅 {created[:10]}</span>")
        if score is not None:
            bar_width = int(score * 80)
            meta_parts.append(
                f'<span>Relevance <span class="relevance-bar" style="width:{bar_width}px"></span> {score:.0%}</span>'
            )

        meta_html = " ".join(meta_parts) if meta_parts else ""

        st.markdown(
            f"""
            <div class="mem-card">
                <div class="mem-text">{mem_text}</div>
                <div class="mem-meta">{meta_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_edit, col_del, col_space = st.columns([1, 1, 4])
        edit_key = f"edit_{mem_id}"

        with col_edit:
            if st.button("✏️ Edit", key=f"btn_edit_{mem_id}"):
                st.session_state[edit_key] = True

        with col_del:
            if st.button("🗑️ Delete", key=f"btn_del_{mem_id}"):
                if mm.delete_memory(mem_id):
                    st.success("Memory deleted.")
                    st.rerun()
                else:
                    st.error("Failed to delete.")

        if st.session_state.get(edit_key):
            new_text = st.text_area(
                "Edit memory",
                value=mem_text,
                key=f"ta_{mem_id}",
                label_visibility="collapsed",
            )
            ec1, ec2, _ = st.columns([1, 1, 4])
            with ec1:
                if st.button("💾 Save", key=f"save_{mem_id}"):
                    if mm.update_memory(mem_id, new_text):
                        st.session_state[edit_key] = False
                        st.success("Memory updated.")
                        st.rerun()
                    else:
                        st.error("Failed to update.")
            with ec2:
                if st.button("Cancel", key=f"cancel_{mem_id}"):
                    st.session_state[edit_key] = False
                    st.rerun()

# ---------------------------------------------------------------------------
# History viewer
# ---------------------------------------------------------------------------
st.divider()
with st.expander("🕐 View memory change history"):
    mem_id_input = st.text_input(
        "Enter a memory ID to see its history",
        label_visibility="collapsed",
        placeholder="Paste a memory ID here...",
    )
    if mem_id_input:
        history = mm.get_memory_history(mem_id_input)
        if history:
            for entry in history:
                st.json(entry)
        else:
            st.info("No history found for this ID.")
