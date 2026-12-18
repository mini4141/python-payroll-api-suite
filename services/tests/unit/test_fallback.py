import httpx

from invoicing.categorise import categorise, fallback


def test_keyword_fallback_categories():
    assert fallback("Gross salaries, Sales team (10 employees)") == "salaries"
    assert fallback("Employer social security contributions, Sales") == "taxes"
    assert fallback("Private health insurance top-up, 10 members") == "benefits"
    assert fallback("Employer of record service fee, 10 x EUR 199.00") == "fees"
    assert fallback("Office plants") == "other"


async def test_llm_unreachable_uses_fallback_and_marks_source(monkeypatch):
    monkeypatch.setenv("LLM_URL", "http://127.0.0.1:9")  # nothing listens on the discard port
    from common.config import settings

    settings.cache_clear()
    async with httpx.AsyncClient() as client:
        assert await categorise("Private health insurance top-up, 3 members", client) == ("benefits", "fallback")
    settings.cache_clear()
