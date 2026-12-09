from src import cle, config


def test_lit_le_nom_choisi(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    f = tmp_path / "secrets.toml"
    f.write_text(f'{config.NOM_SECRET_CLE} = "abc123"\n', encoding="utf-8")
    assert config.NOM_SECRET_CLE == "A-S-D_API_KEY"
    assert cle.lire_cle(f) == "abc123"


def test_absente(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert cle.lire_cle(tmp_path / "rien.toml") is None


def test_variable_environnement(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "env")
    assert cle.lire_cle(tmp_path / "rien.toml") == "env"
