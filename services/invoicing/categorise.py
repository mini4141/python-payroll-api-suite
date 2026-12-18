"""Invoice line categorisation by a local LLM (llama.cpp server, OpenAI-compatible) with a keyword fallback."""

import asyncio
import json
import logging
import time

import httpx

from common.config import settings
from common.logs import log

CATEGORIES = ["salaries", "taxes", "benefits", "fees", "other"]
KEYWORDS = {
    "salaries": ("salary", "salaries", "wage", "payroll", "bonus"),
    "taxes": ("tax", "social security", "contribution", "withholding"),
    "benefits": ("insurance", "pension", "benefit", "meal", "health"),
    "fees": ("fee", "service", "charge", "commission"),
}
PROMPT = (
    "Classify one line of a payroll invoice into exactly one category: salaries, taxes, benefits, fees, other. "
    "Employer social security is taxes. Insurance and pensions are benefits. Provider charges are fees. "
    'Answer as JSON {"category": "..."}.'
)
SCHEMA = {"type": "object", "properties": {"category": {"enum": CATEGORIES}}, "required": ["category"]}

logger = logging.getLogger("invoicing.llm")
_sem: asyncio.Semaphore | None = None


def fallback(text: str) -> str:
    lower = text.lower()
    for category, words in KEYWORDS.items():
        if any(w in lower for w in words):
            return category
    return "other"


async def categorise(text: str, client: httpx.AsyncClient) -> tuple[str, str]:
    """Returns (category, source) where source is `llm` or `fallback`. Never raises."""
    global _sem
    cfg = settings()
    _sem = _sem or asyncio.Semaphore(cfg.llm_concurrency)
    started = time.perf_counter()
    try:
        async with _sem:
            resp = await asyncio.wait_for(
                client.post(
                    f"{cfg.llm_url}/v1/chat/completions",
                    json={
                        "model": "local",
                        "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}],
                        "temperature": 0,
                        "max_tokens": 16,
                        "response_format": {"type": "json_schema", "json_schema": {"name": "c", "schema": SCHEMA}},
                    },
                ),
                timeout=cfg.llm_timeout_seconds,
            )
        resp.raise_for_status()
        category = json.loads(resp.json()["choices"][0]["message"]["content"])["category"]
        if category not in CATEGORIES:
            raise ValueError(f"unknown category {category!r}")
        log(
            logger,
            "llm categorised line",
            text=text,
            category=category,
            source="llm",
            ms=round((time.perf_counter() - started) * 1000),
        )
        return category, "llm"
    except Exception as exc:  # timeout, connection error, bad JSON: keyword fallback
        category = fallback(text)
        log(
            logger,
            "llm unavailable, keyword fallback",
            text=text,
            category=category,
            source="fallback",
            error=type(exc).__name__,
            ms=round((time.perf_counter() - started) * 1000),
        )
        return category, "fallback"
