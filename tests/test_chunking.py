from __future__ import annotations

from imperialrag.chunking import chunk_page
from imperialrag.factory import load_pages
from imperialrag.models import Page


def test_sample_is_one_page():
    pages = load_pages(__import__("pathlib").Path(__file__).parents[1] / "data" / "samples")
    assert len(pages) == 1
    assert pages[0].page == 1


def test_chunks_keep_page_and_volume(chunks):
    assert chunks
    assert all(chunk.page == 1 for chunk in chunks)
    assert all(chunk.volume == "1689_crimean" for chunk in chunks)
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)


def test_chunks_are_bounded(chunks):
    assert all(chunk.text for chunk in chunks)
    assert all(len(chunk.text) <= 1150 for chunk in chunks)


def test_article_markers_split_chunks():
    page = Page(
        volume="vol",
        page=2,
        text="Ст. 12. Первая статья.\nПродолжение первой.\nСт. 13. Вторая статья.",
    )
    chunks = chunk_page(page)
    assert [chunk.article for chunk in chunks] == ["12", "13"]
    assert all(chunk.page == 2 for chunk in chunks)


def test_broken_word_is_repaired():
    page = Page(volume="vol", page=1, text="Царскаго Величе. ства подданнаго")
    chunks = chunk_page(page)
    assert "Величества" in chunks[0].text


def test_law_header_starts_new_chunk():
    page = Page(
        volume="vol",
        page=1,
        text=(
            "Колонтитул 1689\n"
            "хвост предыдущего закона.\n"
            "1340. — Іюня 19. Похвальная грамота\n"
            "Князю Василію Васильевичу Голицыну."
        ),
    )
    chunks = chunk_page(page)
    assert any(chunk.text.startswith("1340.") for chunk in chunks)
    law_chunk = next(chunk for chunk in chunks if chunk.text.startswith("1340."))
    assert "Похвальная грамота" in law_chunk.text
