import os
import sys
import time

import httpx

_HELP_CACHE: dict[tuple[str, str], tuple[float, str]] = {}


def embed(text):
    base = os.getenv('OLLAMA_URL', '').rstrip('/')
    model = os.getenv('OLLAMA_EMBED_MODEL', '')
    if not base or not model:
        return None
    response = httpx.post(f'{base}/api/embed', json={'model': model, 'input': text, 'truncate': True}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    rows = payload.get('embeddings') if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], list):
        raise ValueError('The configured Ollama model returned no embedding vector')
    values = rows[0]
    if len(values) != 768 or any(type(value) not in (int, float) or
                                 not -sys.float_info.max <= value <= sys.float_info.max for value in values):
        raise ValueError('The configured Ollama model must return 768 finite dimensions')
    return values


def format_hint(question):
    key = os.getenv('GEMINI_API_KEY', '')
    model = os.getenv('GEMINI_MODEL', '')
    if not key or not model or os.getenv('MARG_ENABLE_GEMINI') != '1':
        return None
    prompts = {
        'mapping': 'Explain in under 100 words how a user should format generic CSV headers asset_id, span_m and chainage for import. Do not give engineering advice.',
        'proof': 'Explain in under 100 words how an operator uses a source locator and a calculation trace to review a record. Do not give engineering advice.',
    }
    if question not in prompts:
        raise ValueError('Unsupported help topic')
    cache_key = (model, question)
    cached = _HELP_CACHE.get(cache_key)
    if cached and time.monotonic() - cached[0] < 300:
        return cached[1]
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    body = {'contents': [{'parts': [{'text': prompts[question]}]}]}
    response = None
    for attempt in range(3):
        response = httpx.post(url, headers={'x-goog-api-key': key}, json=body, timeout=20)
        if response.status_code not in (429, 503) or attempt == 2:
            break
        time.sleep(0.5 * (2 ** attempt))
    response.raise_for_status()
    payload = response.json()
    candidates = payload.get('candidates') if isinstance(payload, dict) else None
    first = candidates[0] if isinstance(candidates, list) and candidates else None
    content = first.get('content') if isinstance(first, dict) else None
    parts = content.get('parts') if isinstance(content, dict) else None
    part = parts[0] if isinstance(parts, list) and parts else None
    text = part.get('text') if isinstance(part, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise ValueError('The configured Gemini model returned no help text')
    _HELP_CACHE[cache_key] = (time.monotonic(), text)
    return text
