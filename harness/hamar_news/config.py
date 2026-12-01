"""Load and save config.json. The summary language, model and think setting persist here between runs."""

import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "config.json"
ENV_PATH = REPO_ROOT / ".env"

DEFAULTS = {
    "language": "English",
    "ollama_url": "http://localhost:11434",
    # Default model since 01.12 (task 015, decision a); llama3.2:3b is in config.model-small.json.
    "model": "qwen3.5:9b-q4_K_M",
    # Thinking models (Qwen 3.x) reason before answering; false keeps runs fast. None = not sent.
    "think": False,
    "num_ctx": 8192,
    "max_input_tokens": 6000,
    "max_listing_pages": 3,
    "request_delay_seconds": 5,
    "max_attempts": 3,
    # Kill switch (task 016): halt if more than 30 % withheld or more than 4 model calls per article.
    "halt_withheld_ratio": 0.3,
    "max_model_calls_per_article": 4,
    "profiles": {
        "prod": {"interval_seconds": 6 * 60 * 60},
        "test": {"interval_seconds": 30},
    },
}


def load_config(path: Path = CONFIG_PATH) -> dict:
    config = json.loads(json.dumps(DEFAULTS))  # deep copy
    if path.exists():
        config.update(json.loads(path.read_text(encoding="utf-8")))
    _load_env_file()
    if os.environ.get("OLLAMA_URL"):
        config["ollama_url"] = os.environ["OLLAMA_URL"]
    return config


# Settings the command line may change. Values that came from the environment are never saved.
PERSISTED_KEYS = ("language", "model", "think")


def save_config(config: dict, path: Path = CONFIG_PATH, keys: tuple[str, ...] = PERSISTED_KEYS) -> None:
    on_disk = json.loads(path.read_text(encoding="utf-8")) if path.exists() else dict(DEFAULTS)
    for key in keys:
        if key not in PERSISTED_KEYS:
            raise ValueError(f"'{key}' is not a setting the command line may save")
        on_disk[key] = config[key]
    path.write_text(json.dumps(on_disk, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _set(key: str, value, path: Path) -> dict:
    config = load_config(path)
    config[key] = value
    save_config(config, path, keys=(key,))  # only this key: --language must not write "think": null
    return config


def _non_empty(value: str, what: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{what} must not be empty")
    return value


def set_language(language: str, path: Path = CONFIG_PATH) -> dict:
    return _set("language", _non_empty(language, "Language"), path)


def set_model(model: str, path: Path = CONFIG_PATH) -> dict:
    """The Ollama model tag, e.g. llama3.2:3b or qwen3.5:9b-q4_K_M (check it with `ollama list`)."""
    return _set("model", _non_empty(model, "Model"), path)


def set_think(think: bool | None, path: Path = CONFIG_PATH) -> dict:
    return _set("think", think, path)


def interval_for(config: dict, profile: str) -> int:
    try:
        return int(config["profiles"][profile]["interval_seconds"])
    except KeyError:
        raise ValueError(f"Unknown profile '{profile}'; known: {', '.join(config['profiles'])}")


def _load_env_file() -> None:
    """Minimal .env loader (KEY=VALUE lines). Existing environment variables win."""
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)
