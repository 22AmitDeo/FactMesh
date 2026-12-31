from types import SimpleNamespace

import pytest

from app.config import settings
from app.services.llm_client import LLMClient


def judge(subject_a, value_a, subject_b, value_b):
    client = LLMClient()
    client.groq_client = client.gemini_client = None
    return client.generate_json(
        "Judge the relationship between Fact A and Fact B:\n"
        f"--- FACT A ---\nSubject: {subject_a}\nValue: {value_a}\nTime Scope: FY24\n"
        f"--- FACT B ---\nSubject: {subject_b}\nValue: {value_b}\nTime Scope: FY24\n"
        "Provide your judgment as JSON."
    )["type"]


def test_offline_rules_do_not_compare_different_metrics():
    assert judge("terminal area", "1.2 million", "freight volume", "373,854") == "unrelated"
    assert judge("revenue from operations", "8,142", "the revenue operations", "7,225") == "contradicts"


def test_gemini_client_starts_with_the_installed_package(monkeypatch):
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    assert LLMClient().gemini_client is not None


def test_gemini_answers_when_groq_fails():
    def groq_fails(**_):
        raise RuntimeError("rate limited")

    client = LLMClient()
    client.groq_client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=groq_fails)))
    client.gemini_client = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **_: SimpleNamespace(text='{"facts": []}'))
    )
    assert client.generate_json("text") == {"facts": []}


def test_failed_model_is_not_replaced_by_keyword_rules():
    client = LLMClient()
    client.groq_client = SimpleNamespace()
    client.gemini_client = None
    with pytest.raises(RuntimeError):
        client.generate_json("Revenue was INR 100 Crores in FY24.")
