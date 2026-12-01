"""The local model through Ollama /api/chat (standard library only). Nothing leaves the machine."""
import json
import time
import urllib.request

DEFAULT_MODEL = "qwen3.5:9b-q4_K_M"
DEFAULT_URL = "http://localhost:11434"


class OllamaModel:
    """chat() returns message.content; `format` is the JSON schema (Ollama structured output)."""

    def __init__(self, model: str = DEFAULT_MODEL, url: str = DEFAULT_URL, think: bool = True,
                 num_ctx: int = 8192, timeout: float = 1800):
        if not url.startswith(("http://localhost", "http://127.0.0.1")):
            raise ValueError("the judge only talks to a local Ollama")
        self.model, self.url, self.think, self.num_ctx, self.timeout = model, url, think, num_ctx, timeout
        self.stats = []  # one entry per call: seconds, tokens, thinking characters

    def chat(self, messages, schema, temperature=0.0, seed=None):
        options = {"temperature": temperature, "num_ctx": self.num_ctx}
        if seed is not None:
            options["seed"] = seed
        body = {"model": self.model, "messages": messages, "stream": False, "think": self.think,
                "format": schema, "options": options}
        req = urllib.request.Request(self.url + "/api/chat", data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            out = json.loads(r.read().decode("utf-8"))
        msg = out.get("message", {})
        self.stats.append({"seconds": round(time.monotonic() - t0, 1),
                           "prompt_tokens": out.get("prompt_eval_count"),
                           "output_tokens": out.get("eval_count"),
                           "thinking_chars": len(msg.get("thinking") or ""),
                           "done_reason": out.get("done_reason")})
        return msg.get("content", "")
