import pytest

from tridoc.mesures import cer, levenshtein, normaliser


def test_levenshtein():
    assert levenshtein("", "abc") == 3
    assert levenshtein("chat", "chat") == 0
    assert levenshtein("chat", "chats") == 1
    assert levenshtein("niche", "chien") == 4


def test_cer_ignore_la_mise_en_page():
    assert normaliser(" a\n\n b  c ") == "a b c"
    assert cer("Montant total\n: 12,00 €", "Montant  total : 12,00 €") == 0.0
    assert cer("abcd", "abce") == pytest.approx(0.25)
    assert cer("", "") == 0.0
    assert cer("", "x") == 1.0
