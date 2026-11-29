from __future__ import annotations

from imperialrag.pipeline import RAGPipeline


class CitationRetryLLM:
    def __init__(self) -> None:
        self.calls = 0

    def generate(self, system: str, user: str, **kwargs) -> str:
        self.calls += 1
        if self.calls == 1:
            return "Крымские люди были побиты."
        return "Крымские люди были побиты [1]."


def test_answer_has_citation_and_source(pipeline):
    answer = pipeline.answer("Что сделали с крымскими людьми за Белозеркой?")
    assert not answer.refused
    assert answer.citations
    assert any("Крымскихъ людей побили" in hit.chunk.text for hit in answer.sources)


def test_missing_citation_is_retried(pipeline):
    llm = CitationRetryLLM()
    guarded = RAGPipeline(pipeline.retriever, llm, top_k=3)
    answer = guarded.answer("Что сделали с крымскими людьми за Белозеркой?")
    assert llm.calls == 2
    assert answer.citations == [1]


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
