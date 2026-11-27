from __future__ import annotations

from imperialrag.normalize import (
    dehyphenate,
    normalize_for_index,
    normalize_old_orthography,
)


def test_yat_and_i_decimal():
    assert normalize_old_orthography("Божіею милостію") == "Божиею милостию"
    assert normalize_old_orthography("Россійской Имперіи") == "Российской Империи"


def test_uppercase_old_letters():
    assert normalize_old_orthography("ЦАРСТВОВАНІЕ") == "ЦАРСТВОВАНИЕ"
    assert normalize_old_orthography("ГОСѴДАРЕЙ") == "ГОСУДАРЕЙ"


def test_fita_and_izhitsa():
    assert normalize_old_orthography("Ѳеодоръ") == "Феодор"
    assert normalize_old_orthography("ѵпостась") == "ипостась"


def test_hard_sign_only_at_word_end():
    assert normalize_old_orthography("Сводъ законовъ") == "Свод законов"
    assert normalize_old_orthography("объявленіе") == "объявление"


def test_hard_sign_before_punctuation():
    assert normalize_old_orthography("Законъ.") == "Закон."


def test_dehyphenation():
    assert dehyphenate("Вели-кія") == "Великія"
    assert dehyphenate("Санкт-Петербург") == "Санкт-Петербург"
    assert dehyphenate("кто-то") == "кто-то"
    assert dehyphenate("по-русски") == "по-русски"


def test_soft_hyphen_does_not_split_word():
    assert normalize_for_index("Стри\u00adжева") == "стрижева"
    assert normalize_for_index("Госу\u00adдарь") == "государь"


def test_index_normalization_lowercases_and_collapses_spaces():
    assert normalize_for_index("Сводъ   Законовъ") == "свод законов"
    assert normalize_for_index("Вели-кія и Малыя") == "великия и малыя"
