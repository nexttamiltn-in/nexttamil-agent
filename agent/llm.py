"""Gemini (free tier): model fallback, dead-model memory, cool-downs, time budget, robust JSON parsing."""
import json
import os
import random
import re
import time

import requests

from . import config

API = "https://generativelanguage.googleapis.com/v1beta"
# tried in this order: full flash models first (longer articles), lite models as backup
DEFAULT_MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash",
                  "gemini-flash-lite-latest", "gemini-3.5-flash-lite"]
DEADLINE = None     # set by main.py for every post: time.monotonic() value after which we give up
DEAD = {}           # model -> reason: never try again during this run (404, daily quota finished, 403)
COOL = {}           # model -> time.monotonic() until which we skip it (limits, overload, timeout)
GOOD = [None]       # last model that worked (only used for the log line)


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
        skip = ("image", "tts", "live", "exp", "audio", "omni", "2.0", "2.5")
        flash = [n for n in names if "flash" in n and not any(x in n for x in skip)]
        flash.sort(key=lambda n: (0 if "latest" in n else 1, n))
        return flash[:5]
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
    """Returns (ok, result_or_error_text)."""
    gen = {"temperature": temperature, "topP": 0.95, "maxOutputTokens": 8192, "responseMimeType": "application/json"}
    last = "no attempt made"
    for attempt in range(retries):
        _check_deadline()
        payload = {"systemInstruction": {"parts": [{"text": system}]},
                   "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gen}
        try:
            r = requests.post("%s/models/%s:generateContent?key=%s" % (API, model, _key()), json=payload, timeout=90)
        except requests.RequestException as e:
            last = "%s network error: %s" % (model, type(e).__name__)   # never print the URL (it has the key)
            COOL[model] = time.monotonic() + 180                        # slow model -> move to the next one
            break
        if r.status_code == 200:
            try:
                cands = r.json().get("candidates") or []
                text = "".join(p.get("text", "") for p in cands[0]["content"]["parts"])
                return True, _parse(text)
            except Exception as e:  # blocked / truncated / bad JSON -> retry
                last = "%s bad response: %s" % (model, e)
                time.sleep(3)
                continue
        body = r.text
        last = "%s HTTP %s: %s" % (model, r.status_code, " ".join(body.split())[:200])
        flat = body.lower().replace(" ", "").replace("_", "")
        if r.status_code in (404, 403):
            DEAD[model] = last
            break
        if r.status_code == 429:
            if "perday" in flat or "limit:0" in flat:
                DEAD[model] = last        # free quota of this model is finished / not available for this key
                break
            COOL[model] = time.monotonic() + 75
            break                         # per-minute limit -> use another model now, come back later
        if r.status_code in (500, 502, 503, 504):
            if attempt + 1 < retries:
                time.sleep(6 + random.random() * 3)   # overloaded -> one short retry
                continue
            COOL[model] = time.monotonic() + 120      # still overloaded -> skip it for 2 minutes
            break
        break   # other 400: this model will not work for this request
    return False, last


def generate_json(system, prompt, temperature=0.85, retries=2):
    configured = [m for m in (config.GEMINI_MODELS or []) if "2.5" not in m and "2.0" not in m]
    configured = configured or list(DEFAULT_MODELS)
    tried, last, discovered = [], "no model was tried", None
    for _round in range(3):
        for batch in ("configured", "discovered"):
            if batch == "configured":
                models = configured
            else:
                if discovered is None:
                    discovered = _discover_models()
                models = [m for m in discovered if m not in configured]
            for model in models:
                if model in DEAD or COOL.get(model, 0) > time.monotonic():
                    continue
                tried.append(model)
                ok, res = _call_model(model, system, prompt, temperature, retries)
                if ok:
                    if GOOD[0] != model:
                        print("   using Gemini model:", model)
                    GOOD[0] = model
                    return res
                last = res
                print("   gemini %s failed -> %s" % (model, res[:170]))
        waits = [t - time.monotonic() for m, t in COOL.items() if m not in DEAD and t > time.monotonic()]
        if not waits:
            break
        _check_deadline()
        time.sleep(min(60, max(1, min(waits))))      # every usable model is cooling down -> wait a little
    dead = "; ".join("%s: %s" % (m, r[:70]) for m, r in DEAD.items())
    raise LLMError("All Gemini models failed. tried=%s | last=%s | unavailable=%s" % (", ".join(tried) or "none", last, dead or "none"))
