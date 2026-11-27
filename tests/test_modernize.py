from __future__ import annotations

from imperialrag.modernize import (
    build_llm_prompt,
    find_archaic_terms,
    modernize_spelling,
)


def test_adjective_endings():
    assert modernize_spelling("Великаго Государя") == "Великого Государя"
    assert modernize_spelling("Малыя и Бѣлыя Россіи") == "Малые и Белые России"
    assert modernize_spelling("Великія Княжны") == "Великие Княжны"


def test_hard_sign_and_service_words():
    assert modernize_spelling("Сводъ законовъ") == "Свод законов"
    assert modernize_spelling("дабы учинить") == "чтобы учинить"


def test_case_is_preserved():
    assert modernize_spelling("ДАБЫ") == "ЧТОБЫ"
    assert modernize_spelling("Дабы") == "Чтобы"


def test_archaic_terms_are_detected_not_replaced():
    hits = find_archaic_terms("положившихъ животъ свой на полѣ брани")
    assert any(hit.term == "живот" for hit in hits)


def test_prompt_contains_glossary_hint():
    prompt = build_llm_prompt("животъ свой")
    assert "жизнь" in prompt
    assert "JSON" in prompt
