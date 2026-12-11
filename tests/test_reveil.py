"""Le script de réveil, testé sur deux fausses pages locales (aucun accès à Internet)."""
import pytest

pytest.importorskip("playwright")
from outils.reveil import reveiller  # noqa: E402

ENDORMIE = ('<p>Zzzz</p><button onclick="setTimeout(() => this.remove(), 500)">'
            'Yes, get this app back up!</button>')


def test_appli_endormie_reveillee(tmp_path):
    f = tmp_path / "dort.html"
    f.write_text(ENDORMIE, encoding="utf-8")
    assert reveiller(f.as_uri(), attente_ms=5_000) == "reveillee"


def test_appli_deja_eveillee(tmp_path):
    f = tmp_path / "eveil.html"
    f.write_text("<h1>Assistant SQL</h1>", encoding="utf-8")
    assert reveiller(f.as_uri()) == "eveillee"


def test_echec_signale(tmp_path):
    f = tmp_path / "bloquee.html"
    f.write_text("<button>Yes, get this app back up!</button>", encoding="utf-8")
    with pytest.raises(RuntimeError):
        reveiller(f.as_uri(), attente_ms=2_000)
