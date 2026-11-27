from __future__ import annotations


def test_answer_has_citation_and_source(pipeline):
    answer = pipeline.answer("Что сделали с крымскими людьми за Белозеркой?")
    assert not answer.refused
    assert answer.citations
    assert any("Крымскихъ людей побили" in hit.chunk.text for hit in answer.sources)


def test_refuses_when_no_data(pipeline):
    answer = pipeline.answer("Какая погода в Париже?")
    assert answer.refused
    assert answer.citations == []


def test_source_metadata_is_present(pipeline):
    answer = pipeline.answer("Кто такой Мазепа?")
    assert answer.sources
    top = answer.sources[0].chunk
    assert top.volume == "1689_crimean"
    assert top.page == 1
