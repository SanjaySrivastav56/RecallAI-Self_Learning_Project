import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Mem0 sends anonymous usage telemetry by default, and keeps its own local
# Qdrant store for it at ~/.mem0/migrations_qdrant - shared across restarts
# and unrelated to this app's own memory storage. On a host that hard-kills
# the process (Streamlit Cloud), that store's lock file can get stuck and
# break memory for everyone. Must be set before `mem0` is first imported.
os.environ.setdefault("MEM0_TELEMETRY", "False")

PROJECT_DIR = Path(__file__).parent
DATA_DIR = PROJECT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULT_SETTINGS = {
    "llm_provider": "groq",
    "user_id": "default_user",
    "groq_model": "openai/gpt-oss-120b",
    "openai_model": "gpt-4o-mini",
    "ollama_model": "llama3.2",
    "ollama_url": "http://localhost:11434",
    "temperature": 0.7,
    "max_tokens": 2000,
}

LLM_PROVIDER_INFO = {
    "groq": {
        "name": "Groq",
        "description": "Free tier with fast inference. Uses open-source models.",
        "cost": "Free (rate-limited)",
        "requires": ["GROQ_API_KEY"],
        "models": ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
    },
    "openai": {
        "name": "OpenAI",
        "description": "Most reliable. Best quality responses.",
        "cost": "~$0.01-0.05 per conversation",
        "requires": ["OPENAI_API_KEY"],
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo"],
    },
    "ollama": {
        "name": "Ollama",
        "description": "Fully local and offline. No API keys needed.",
        "cost": "Free (runs on your hardware)",
        "requires": [],
        "models": ["llama3.2", "llama3.1", "mistral", "mixtral"],
    },
}


def load_settings():
    settings = DEFAULT_SETTINGS.copy()
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE) as f:
                saved = json.load(f)
            settings.update(saved)
        except (json.JSONDecodeError, IOError):
            pass
    return settings


def save_settings(settings):
    DATA_DIR.mkdir(exist_ok=True)
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2)


def save_env_key(key_name, value):
    env_path = PROJECT_DIR / ".env"
    lines = []
    if env_path.exists():
        with open(env_path) as f:
            lines = f.readlines()

    updated = False
    for i, line in enumerate(lines):
        if line.strip().startswith(f"{key_name}="):
            lines[i] = f"{key_name}={value}\n"
            updated = True
            break
    if not updated:
        lines.append(f"{key_name}={value}\n")

    with open(env_path, "w") as f:
        f.writelines(lines)
    os.environ[key_name] = value


def _get_secret(key):
    val = os.getenv(key, "")
    if val:
        return val
    try:
        import streamlit as st
        return st.secrets.get(key, "")
    except Exception:
        return ""


def is_public_mode():
    flag = str(_get_secret("PUBLIC_MODE")).strip().lower()
    if flag:
        return flag in ("1", "true", "yes")
    # Streamlit Community Cloud checks repositories out under /mount/src
    return PROJECT_DIR.as_posix().startswith("/mount/src")


def _get_vector_store_config(embed_dims):
    config = {
        "collection_name": "recallai_memories",
        "embedding_model_dims": embed_dims,
    }
    url = _get_secret("QDRANT_URL")
    if url:
        config.update(url=url, api_key=_get_secret("QDRANT_API_KEY"))
    elif is_public_mode():
        # On-disk local Qdrant keeps a lock file that a hard container
        # restart (as Streamlit Cloud does) can leave stuck, breaking every
        # future boot. Hosted memory isn't guaranteed to survive a restart
        # anyway without Qdrant Cloud, so in-memory storage costs nothing
        # real here and removes the lock problem entirely.
        config.update(path=":memory:")
    else:
        config.update(path=str(DATA_DIR / "qdrant"), on_disk=True)
    return {"provider": "qdrant", "config": config}


def get_api_key(provider):
    if provider == "groq":
        return _get_secret("GROQ_API_KEY")
    elif provider == "openai":
        return _get_secret("OPENAI_API_KEY")
    elif provider == "ollama":
        return "ollama"
    return ""


def _get_embedder_config():
    openai_key = _get_secret("OPENAI_API_KEY")
    if openai_key:
        return (
            {
                "provider": "openai",
                "config": {
                    "model": "text-embedding-3-small",
                    "embedding_dims": 1536,
                },
            },
            1536,
        )
    return (
        {
            "provider": "huggingface",
            "config": {
                "model": "all-MiniLM-L6-v2",
                "embedding_dims": 384,
            },
        },
        384,
    )


def get_mem0_config(settings=None):
    if settings is None:
        settings = load_settings()

    provider = settings["llm_provider"]

    if provider == "ollama":
        embedder_config = {
            "provider": "ollama",
            "config": {
                "model": "nomic-embed-text",
                "embedding_dims": 768,
                "ollama_base_url": settings.get("ollama_url", "http://localhost:11434"),
            },
        }
        embed_dims = 768
    else:
        embedder_config, embed_dims = _get_embedder_config()

    llm_configs = {
        "groq": {
            "provider": "groq",
            "config": {
                # Deliberately not settings["groq_model"]: fact-extraction prompts are
                # long, and the 120b chat model's free-tier token budget (TPM) is too
                # small for them, causing Groq to reject the request with a 413.
                "model": "openai/gpt-oss-20b",
                "temperature": 0.1,
                "max_tokens": 500,
            },
        },
        "openai": {
            "provider": "openai",
            "config": {
                "model": settings.get("openai_model", "gpt-4o-mini"),
                "temperature": 0.1,
                "max_tokens": 1500,
            },
        },
        "ollama": {
            "provider": "ollama",
            "config": {
                "model": settings.get("ollama_model", "llama3.2"),
                "temperature": 0.1,
                "max_tokens": 1500,
                "ollama_base_url": settings.get("ollama_url", "http://localhost:11434"),
            },
        },
    }

    return {
        "llm": llm_configs.get(provider, llm_configs["groq"]),
        "embedder": embedder_config,
        "vector_store": _get_vector_store_config(embed_dims),
    }


def get_chat_config(settings=None):
    if settings is None:
        settings = load_settings()

    provider = settings["llm_provider"]
    temp = settings.get("temperature", 0.7)
    max_tok = settings.get("max_tokens", 2000)

    configs = {
        "groq": {
            "api_key": _get_secret("GROQ_API_KEY"),
            "base_url": "https://api.groq.com/openai/v1",
            "model": settings.get("groq_model", "openai/gpt-oss-120b"),
        },
        "openai": {
            "api_key": _get_secret("OPENAI_API_KEY"),
            "base_url": "https://api.openai.com/v1",
            "model": settings.get("openai_model", "gpt-4o-mini"),
        },
        "ollama": {
            "api_key": "ollama",
            "base_url": f"{settings.get('ollama_url', 'http://localhost:11434')}/v1",
            "model": settings.get("ollama_model", "llama3.2"),
        },
    }

    cfg = configs.get(provider, configs["groq"])
    cfg["temperature"] = temp
    cfg["max_tokens"] = max_tok
    return cfg


def check_provider_ready(provider):
    if provider == "ollama":
        return True, "Ollama requires no API key. Make sure the Ollama server is running."
    key = get_api_key(provider)
    if not key:
        env_var = LLM_PROVIDER_INFO[provider]["requires"][0]
        return False, f"Set {env_var} in your .env file or in Settings."
    return True, "Ready"
