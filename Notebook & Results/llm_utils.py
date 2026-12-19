"""llm_utils.py - small helper module shared by the notebook and the Streamlit app.

Keeps all Gemini calls in one place so the API key is loaded safely (from .env)
and never printed.
"""
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads GEMINI_API_KEY (and MODEL_ID) from the .env file

# Exact model ID is stored in .env so it is easy to change when models are retired.
MODEL_ID = os.getenv("MODEL_ID", "gemini-2.5-flash")
VALID_LABELS = ["positive", "neutral", "negative"]


def get_client():
    """Create a Gemini client. Raises a clear error if the key is missing (never prints it)."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not found. Add it to your .env file.")
    return genai.Client(api_key=key)


def ask_gemini(prompt, system=None, temperature=None, top_p=None, top_k=None,
               max_tokens=None, stop=None, seed=None, model=None):
    """Call Gemini once and return a dict: text, tokens, latency, error.

    Any API error (for example a rejected parameter) is returned in 'error'
    instead of crashing, so we can record it as a finding.
    """
    client = get_client()
    cfg = {}
    if system is not None:
        cfg["system_instruction"] = system
    if temperature is not None:
        cfg["temperature"] = temperature
    if top_p is not None:
        cfg["top_p"] = top_p
    if top_k is not None:
        cfg["top_k"] = top_k
    if max_tokens is not None:
        cfg["max_output_tokens"] = max_tokens
    if stop is not None:
        cfg["stop_sequences"] = stop
    if seed is not None:
        cfg["seed"] = seed

    start = time.time()
    try:
        resp = client.models.generate_content(
            model=model or MODEL_ID,
            contents=prompt,
            config=types.GenerateContentConfig(**cfg),
        )
        latency = time.time() - start
        usage = resp.usage_metadata
        return {
            "text": (resp.text or "").strip(),
            "input_tokens": getattr(usage, "prompt_token_count", None),
            "output_tokens": getattr(usage, "candidates_token_count", None),
            "total_tokens": getattr(usage, "total_token_count", None),
            "latency": round(latency, 3),
            "error": None,
        }
    except Exception as e:  # keep the message: it is a valid finding in Task 5
        return {"text": "", "input_tokens": None, "output_tokens": None,
                "total_tokens": None, "latency": round(time.time() - start, 3),
                "error": str(e)}


def parse_label(text):
    """Turn a model reply into positive / neutral / negative, or 'invalid'."""
    t = (text or "").lower()
    # If the reply is JSON like {"label": "negative"}, look inside it
    for label in VALID_LABELS:
        if f'"{label}"' in t:
            return label
    first = t.strip().split()[0].strip(".,:;!\"'") if t.strip() else ""
    if first in VALID_LABELS:
        return first
    found = [l for l in VALID_LABELS if l in t]
    return found[0] if len(found) == 1 else "invalid"
