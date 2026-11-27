from __future__ import annotations

from pathlib import Path

from imperialrag.factory import load_pages
from imperialrag.io import read_text, split_pages


def test_form_feed_splits_pages():
    assert split_pages("Первая.\fВторая.\f") == ["Первая.", "Вторая."]


def test_reads_cp1251(tmp_path):
    file = tmp_path / "page-0001.txt"
    file.write_bytes("Сводъ законовъ".encode("cp1251"))
    assert "Сводъ" in read_text(file)


def test_page_numbers_from_fine_reader_names(tmp_path):
    (tmp_path / "vol01-0007.txt").write_text("Страница семь", encoding="utf-8")
    (tmp_path / "vol01-0008.txt").write_text("Страница восемь", encoding="utf-8")
    pages = load_pages(tmp_path)
    assert [page.page for page in pages] == [7, 8]


def test_single_file_with_form_feed_becomes_pages(tmp_path):
    file = tmp_path / "vol01.txt"
    file.write_text("Первая.\fВторая.", encoding="utf-8")
    pages = load_pages(file)
    assert [page.page for page in pages] == [1, 2]
    assert pages[1].text == "Вторая."
