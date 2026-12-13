"""llm_utils.py - every Gemini helper lives here (used by the notebook AND the app)."""
import os
import re
import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

from pathlib import Path
load_dotenv(Path(__file__).parent / ".env", override=True)  # key is NEVER printed

# Exact model ID comes from .env. Check ai.google.dev/gemini-api/docs/models on the day you start.
MODEL_ID = os.getenv("MODEL_ID", "gemini-3.5-flash-lite")
LABELS = ["positive", "negative", "neutral"]
TECHNIQUES = ["zero_shot", "one_shot", "few_shot", "role_json", "chain_of_thought"]

_client = None


def get_client():
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")
        _client = genai.Client(api_key=key)
    return _client


def ask(prompt, system=None, temperature=None, top_p=None, top_k=None,
        max_tokens=None, stop=None, seed=None, model=None, retries=3):
    """Call Gemini once. Always returns a dict (never raises) so apps do not crash.

    Returns: text, in_tokens, out_tokens, total_tokens, latency (seconds), error (None if OK).
    """
    cfg = {}
    if system:
        cfg["system_instruction"] = system
    if temperature is not None:
        cfg["temperature"] = temperature
    if top_p is not None:
        cfg["top_p"] = top_p
    if top_k is not None:
        cfg["top_k"] = top_k
    if max_tokens is not None:
        cfg["max_output_tokens"] = max_tokens
    if stop:
        cfg["stop_sequences"] = stop
    if seed is not None:
        cfg["seed"] = seed

    result = {"text": "", "in_tokens": 0, "out_tokens": 0, "total_tokens": 0,
              "latency": 0.0, "error": None}
    for attempt in range(retries):
        start = time.time()
        try:
            resp = get_client().models.generate_content(
                model=model or MODEL_ID,
                contents=prompt,
                config=types.GenerateContentConfig(**cfg),
            )
            u = resp.usage_metadata
            result.update(
                text=(resp.text or "").strip(),
                in_tokens=getattr(u, "prompt_token_count", 0) or 0,
                out_tokens=getattr(u, "candidates_token_count", 0) or 0,
                total_tokens=getattr(u, "total_token_count", 0) or 0,
                latency=round(time.time() - start, 2),
                error=None,
            )
            return result
        except Exception as e:  # noqa: BLE001 - we want to catch every API problem
            msg = str(e)
            key = os.getenv("GEMINI_API_KEY") or "<none>"
            result["error"] = msg.replace(key, "***")  # safety: hide key if it appears
            result["latency"] = round(time.time() - start, 2)
            # Free tier rate limit -> wait and try again
            if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) and attempt < retries - 1:
                time.sleep(20)
                continue
            return result
    return result


# ---------------------------------------------------------------------------
# Prompting techniques for tweet sentiment (Task 4)
# These examples are written by me, so they are OUTSIDE the 30 held-out tweets.
# ---------------------------------------------------------------------------
FEW_SHOT = [
    ("Thanks for getting me home early, the crew was wonderful!", "positive"),
    ("Lost my bag AND waited 2 hours on hold. Terrible service.", "negative"),
    ("What time does the check-in counter open at terminal 2?", "neutral"),
    ("Smooth flight and a comfy seat. Will fly again.", "positive"),
    ("Flight cancelled with no warning. Never flying with you again.", "negative"),
    ("Can I change to an aisle seat on flight 482?", "neutral"),
]

TASK = ("Classify the sentiment of this airline tweet as exactly one of: "
        "positive, negative, neutral.")


def _examples_text(examples):
    return "\n".join(f"Tweet: {t}\nSentiment: {s}\n" for t, s in examples)


def build_prompt(technique, tweet, examples=None):
    """Return (system_instruction, prompt) for a technique."""
    examples = examples if examples is not None else FEW_SHOT
    system = None
    if technique == "zero_shot":
        prompt = f"{TASK}\n\nTweet: {tweet}\nAnswer with one word only."
    elif technique == "one_shot":
        prompt = (f"{TASK}\n\n{_examples_text(examples[:1])}\n"
                  f"Tweet: {tweet}\nSentiment:")
    elif technique == "few_shot":
        prompt = (f"{TASK}\n\n{_examples_text(examples[:6])}\n"
                  f"Tweet: {tweet}\nSentiment:")
    elif technique == "role_json":
        system = ("You are an expert customer-experience analyst for airlines. "
                  "You only reply with valid JSON.")
        prompt = (f"{TASK}\n\nTweet: {tweet}\n\n"
                  'Reply ONLY as JSON like {"sentiment": "negative"}.')
    elif technique == "chain_of_thought":
        prompt = (f"{TASK}\n\nTweet: {tweet}\n\n"
                  "Think step by step in 2-3 short sentences. "
                  "Then end with a final line exactly like: Answer: <label>")
    else:
        raise ValueError(f"Unknown technique: {technique}")
    return system, prompt


def parse_label(text, technique):
    """Turn the model text into positive/negative/neutral, or None if invalid."""
    t = (text or "").lower().strip()
    if technique == "role_json":
        t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.MULTILINE).strip()
        try:
            label = str(json.loads(t).get("sentiment", "")).lower().strip()
            return label if label in LABELS else None
        except Exception:  # noqa: BLE001
            return None
    if technique == "chain_of_thought":
        found = re.findall(r"answer:\s*\**\s*(positive|negative|neutral)", t)
        return found[-1] if found else None
    t = t.strip(" .!\"'*\n")
    return t if t in LABELS else None


def classify_tweet(tweet, technique, examples=None, template=None, **gen):
    """Classify ONE tweet. `template` lets you test an improved prompt (use {tweet})."""
    if template:
        system, prompt = None, template.format(tweet=tweet)
    else:
        system, prompt = build_prompt(technique, tweet, examples)
    out = ask(prompt, system=system, **gen)
    out["label"] = parse_label(out["text"], technique)
    out["prompt"] = (f"[SYSTEM] {system}\n\n" if system else "") + prompt
    return out


def classify_safe(tweet, technique="few_shot", **gen):
    """App-safe version: checks the input first (used for robustness tests)."""
    if tweet is None or not str(tweet).strip():
        return {"label": None, "text": "", "error": "Empty input - please type a tweet.",
                "prompt": "", "in_tokens": 0, "out_tokens": 0, "latency": 0}
    tweet = str(tweet).strip()[:1000]  # cut very long input
    return classify_tweet(tweet, technique, **gen)


# ---------------------------------------------------------------------------
# Generic techniques for the Playground tab (any text, not only tweets)
# ---------------------------------------------------------------------------
GENERIC_TECHNIQUES = ["plain", "role", "few_shot", "chain_of_thought"]


def build_generic_prompt(technique, text):
    system = None
    if technique == "role":
        system = "You are a friendly expert teacher. Explain simply and briefly."
        prompt = text
    elif technique == "few_shot":
        prompt = ("Q: What is a verb?\nA: A word that shows an action.\n\n"
                  "Q: What is a noun?\nA: A word that names a person, place or thing.\n\n"
                  f"Q: {text}\nA:")
    elif technique == "chain_of_thought":
        prompt = f"{text}\n\nThink step by step, then give the final answer."
    else:
        prompt = text
    return system, prompt
