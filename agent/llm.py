"""Gemini (free tier) with retries, model fallback, auto-discovery and robust JSON parsing."""
import json
import os
import random
import re
import time

import requests

from . import config

API = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
DEADLINE = None   # set by main.py for every post: time.monotonic() value after which we give up


class LLMError(Exception):
    pass


def _check_deadline():
    if DEADLINE is not None and time.monotonic() > DEADLINE:
        raise LLMError("time budget for this post is over (Gemini too slow / overloaded)")


def _key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        raise LLMError("GEMINI_API_KEY secret is missing")
    return k


def _discover_models():
    """Ask Google which flash models this key can use (used when the configured names fail)."""
    try:
        r = requests.get("%s/models?key=%s&pageSize=100" % (API, _key()), timeout=30)
        r.raise_for_status()
        names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        flash = sorted([n for n in names if "flash" in n and "image" not in n and "tts" not in n
                        and "live" not in n and "exp" not in n], reverse=True)
        return flash[:4]
    except Exception:
        return []


def _parse(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def _call_model(model, system, prompt, temperature, retries):
    """Returns (True, parsed_json) or (False, error_text)."""
    gen = {"temperature": temperature, "topP": 0.95, "maxOutputTokens": 8192, "responseMimeType": "application/json"}
    if "2.5" in model:
        gen["thinkingConfig"] = {"thinkingBudget": 0}
    last = "no attempt made"
    for attempt in range(retries):
        _check_deadline()
        payload = {"systemInstruction": {"parts": [{"text": system}]},
                   "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gen}
        try:
            r = requests.post("%s/models/%s:generateContent?key=%s" % (API, model, _key()), json=payload, timeout=180)
        except requests.RequestException as e:
            last = "%s network error: %s" % (model, e)
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 200:
            try:
                cands = r.json().get("candidates") or []
                text = "".join(p.get("text", "") for p in cands[0]["content"]["parts"])
                return True, _parse(text)
            except Exception as e:  # blocked / truncated / bad JSON -> retry
                last = "%s bad response: %s" % (model, e)
                time.sleep(3)
                continue
        last = "%s HTTP %s: %s" % (model, r.status_code, r.text[:250])
        if r.status_code == 429:
            if "perday" in r.text.lower().replace(" ", "").replace("_", ""):
                break                                   # today's free quota of this model is finished -> next model
            time.sleep(min(30, 10 * (attempt + 1)))
            continue
        if r.status_code in (500, 502, 503, 504):
            time.sleep(6 * (2 ** attempt) + random.random() * 3)   # overloaded -> short back-off
            continue
        if r.status_code == 400 and "thinking" in r.text.lower() and "thinkingConfig" in gen:
            gen.pop("thinkingConfig", None)
            continue
        break   # 400/403/404: this model will not work, try the next one
    return False, last


def generate_json(system, prompt, temperature=0.85, retries=2):
    configured = list(config.GEMINI_MODELS) or list(DEFAULT_MODELS)
    tried, last = [], "no model was tried"
    for batch in (configured, None):
        models = batch if batch is not None else [m for m in _discover_models() if m not in tried]
        for model in models:
            tried.append(model)
            ok, res = _call_model(model, system, prompt, temperature, retries)
            if ok:
                return res
            last = res
            print("   gemini %s failed -> %s" % (model, res[:160]))
    raise LLMError("All Gemini models failed (%s). Last error: %s" % (", ".join(tried) or "none", last))
