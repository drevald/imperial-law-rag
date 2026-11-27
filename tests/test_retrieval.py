from __future__ import annotations


def test_finds_belozerka_episode(pipeline):
    hits = pipeline.retriever.search("побили крымских людей за Белозеркой", 5)
    assert hits
    assert any(
        "Бѣлозеркою" in hit.chunk.text or "Белозеркою" in hit.chunk.text
        for hit in hits
    )


def test_finds_mazepa(pipeline):
    hits = pipeline.retriever.search("гетман Мазепа", 5)
    assert hits
    assert any("Мазепою" in hit.chunk.text for hit in hits)


def test_volume_filter(pipeline):
    assert pipeline.retriever.search("Мазепа", 5, volume="1689_crimean")
    assert pipeline.retriever.search("Мазепа", 5, volume="other_volume") == []
