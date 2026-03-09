"""Shared Ollama helper — import this in every agent."""
import requests
import json
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/generate"

MODELS = {
    "code": "qwen3:30b-a3b",  # reasoning, code generation, URL analysis
    "fast": "mistral:7b",      # QA, classification, summaries
}


def run_local(prompt: str, model: str = MODELS["code"], system: str = "",
              keep_alive: int = -1) -> str:
    """Send a prompt to Ollama and return the response text.

    keep_alive=-1  keeps model loaded (orchestrator controls unload timing)
    keep_alive=0   unloads model immediately after response
    """
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": keep_alive,
    }
    if system:
        payload["system"] = system

    resp = requests.post(OLLAMA_URL, json=payload, timeout=900)
    resp.raise_for_status()
    return resp.json()["response"]


def unload_model(model: str) -> None:
    """Explicitly unload a model from memory."""
    try:
        requests.post(OLLAMA_URL, json={"model": model, "keep_alive": 0,
                                        "prompt": "", "stream": False}, timeout=30)
    except Exception:
        pass


def save_output(output_file: str, data: dict | list) -> None:
    out = Path(output_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"[saved] {out}")


def load_output(output_file: str) -> dict | list:
    return json.loads(Path(output_file).read_text())
