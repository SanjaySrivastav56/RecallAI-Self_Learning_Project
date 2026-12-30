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

st.set_page_config(page_title="RecallAI - Settings", layout="wide")

st.markdown(
    "<style>.block-container { max-width: 900px; }</style>",
    unsafe_allow_html=True,
)

st.header("Settings")

settings = load_settings()

# ------------------------------------------------------------------
# LLM Provider
# ------------------------------------------------------------------
st.subheader("LLM Provider")

providers = list(LLM_PROVIDER_INFO.keys())
current_idx = providers.index(settings["llm_provider"]) if settings["llm_provider"] in providers else 0

selected_provider = st.radio(
    "Choose your LLM provider",
    providers,
    index=current_idx,
    format_func=lambda p: f"{LLM_PROVIDER_INFO[p]['name']} — {LLM_PROVIDER_INFO[p]['cost']}",
    horizontal=True,
)

info = LLM_PROVIDER_INFO[selected_provider]
st.caption(info["description"])

# API Keys
st.subheader("API Keys")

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
        "OpenAI API Key (optional, for embeddings)",
        value=get_api_key("openai"),
        type="password",
        help="Provides higher quality embeddings. Without it, a local HuggingFace model is used.",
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
        "Ollama runs locally and needs no API key. "
        "Make sure the Ollama application is running and you have pulled a model.\n\n"
        "Quick start:\n"
        "1. Install Ollama from https://ollama.com/download\n"
        "2. Run: `ollama pull llama3.2`\n"
        "3. Run: `ollama pull nomic-embed-text`"
    )
    ollama_url = st.text_input("Ollama Server URL", value=settings.get("ollama_url", "http://localhost:11434"))
    settings["ollama_url"] = ollama_url

# Status
ready, msg = check_provider_ready(selected_provider)
if ready:
    st.success(f"Provider status: {msg}")
else:
    st.warning(f"Provider status: {msg}")

# ------------------------------------------------------------------
# Model Selection
# ------------------------------------------------------------------
st.subheader("Model")

models = info["models"]
model_key = f"{selected_provider}_model"
current_model = settings.get(model_key, models[0])
if current_model not in models:
    models = [current_model] + models

selected_model = st.selectbox("Model", models, index=models.index(current_model))
settings[model_key] = selected_model

# ------------------------------------------------------------------
# Generation
# ------------------------------------------------------------------
st.subheader("Generation")

settings["temperature"] = st.slider(
    "Temperature",
    min_value=0.0,
    max_value=1.5,
    value=float(settings.get("temperature", 0.7)),
    step=0.1,
    help="Higher values produce more creative responses. Lower values are more focused.",
)

settings["max_tokens"] = st.number_input(
    "Max tokens per response",
    min_value=256,
    max_value=8192,
    value=int(settings.get("max_tokens", 2000)),
    step=256,
)

# ------------------------------------------------------------------
# User identity
# ------------------------------------------------------------------
st.subheader("User Identity")
settings["user_id"] = st.text_input(
    "User ID",
    value=settings.get("user_id", "default_user"),
    help="Memories are stored per user. Change this to maintain separate memory profiles.",
)

# ------------------------------------------------------------------
# Save
# ------------------------------------------------------------------
st.divider()

settings["llm_provider"] = selected_provider

if st.button("Save Settings", type="primary", use_container_width=True):
    save_settings(settings)
    st.cache_resource.clear()
    st.success("Settings saved. Services will reinitialise on the next page load.")

# ------------------------------------------------------------------
# Data management
# ------------------------------------------------------------------
st.divider()
st.subheader("Data Management")
st.caption("These actions cannot be undone.")

col1, col2 = st.columns(2)

with col1:
    if st.button("Clear conversation history", use_container_width=True):
        cs = ConversationStore(str(DATA_DIR / "conversations.db"))
        cs.clear_all()
        if "messages" in st.session_state:
            st.session_state.messages = []
        st.success("Conversation history cleared.")

with col2:
    if st.button("Clear all memories", type="secondary", use_container_width=True):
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

# ------------------------------------------------------------------
# System information
# ------------------------------------------------------------------
st.divider()
with st.expander("System Information"):
    st.text(f"Data directory: {DATA_DIR}")
    st.text(f"Provider: {selected_provider}")
    st.text(f"Model: {selected_model}")

    has_groq = bool(os.getenv("GROQ_API_KEY"))
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    st.text(f"GROQ_API_KEY set: {has_groq}")
    st.text(f"OPENAI_API_KEY set: {has_openai}")

    if selected_provider == "groq" and not has_openai:
        st.caption(
            "Embeddings will use a local HuggingFace model (all-MiniLM-L6-v2). "
            "Set OPENAI_API_KEY for OpenAI embeddings instead."
        )
