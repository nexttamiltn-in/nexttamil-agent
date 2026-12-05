"""Gemini (free tier) with retries, model fallback and robust JSON parsing."""
import json
import os
import random
import re
import time

import requests

from . import config

API = "https://generativelanguage.googleapis.com/v1beta"


class LLMError(Exception):
    pass


def _key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        raise LLMError("GEMINI_API_KEY secret is missing")
    return k


def _discover_models():
    try:
        r = requests.get("%s/models?key=%s&pageSize=100" % (API, _key()), timeout=30)
        r.raise_for_status()
        names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
        flash = sorted([n for n in names if "flash" in n and "image" not in n and "tts" not in n
                        and "live" not in n and "preview" not in n and "exp" not in n], reverse=True)
        return flash[:3]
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


def generate_json(system, prompt, temperature=0.85, retries=4):
    models = list(config.GEMINI_MODELS)
    tried_discovery = False
    last = "unknown"
    i = 0
    while i < len(models):
        model = models[i]
        i += 1
        gen = {"temperature": temperature, "topP": 0.95, "maxOutputTokens": 8192,
               "responseMimeType": "application/json"}
        if "2.5" in model:
            gen["thinkingConfig"] = {"thinkingBudget": 0}
        payload = {"systemInstruction": {"parts": [{"text": system}]},
                   "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gen}
        for attempt in range(retries):
            try:
                r = requests.post("%s/models/%s:generateContent?key=%s" % (API, model, _key()),
                                  json=payload, timeout=180)
            except requests.RequestException as e:
                last = "network: %s" % e
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code == 200:
                try:
                    cands = r.json().get("candidates") or []
                    text = "".join(p.get("text", "") for p in cands[0]["content"]["parts"])
                    return _parse(text)
                except Exception as e:  # truncated / bad JSON -> retry
                    last = "bad response from %s: %s" % (model, e)
                    time.sleep(3)
                    continue
            last = "%s HTTP %s: %s" % (model, r.status_code, r.text[:200])
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(90, 8 * (2 ** attempt)) + random.random() * 3)   # overloaded -> back off
                continue
            if r.status_code == 400 and "thinking" in r.text.lower() and "thinkingConfig" in gen:
                gen.pop("thinkingConfig", None)
                continue
            break  # 404 / 403 / other: try next model
        if i >= len(models) and not tried_discovery:
            tried_discovery = True
            models += [m for m in _discover_models() if m not in models]
    raise LLMError("All Gemini models failed. Last error: %s" % last)
