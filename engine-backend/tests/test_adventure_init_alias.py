from __future__ import annotations

from main import normalize_adventure


def test_normalize_adventure_aliases() -> None:
    assert normalize_adventure("drowned_mill") == "drowned_mill"
    assert normalize_adventure("=Drowned_mill") == "drowned_mill"
    assert normalize_adventure("=drowned_mill") == "drowned_mill"
    assert normalize_adventure("drowned-mill") == "drowned_mill"
    assert normalize_adventure("hollowbeck") == "hollowbeck"
    assert normalize_adventure("Hollowbeck_Digging") == "hollowbeck"
    assert normalize_adventure("=hollowbeck") == "hollowbeck"
    assert normalize_adventure(None) is None
