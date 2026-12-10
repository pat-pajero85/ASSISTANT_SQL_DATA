import re
import sqlite3

from src import config
from src.dictionnaire import DESCRIPTIONS, decrire_schema
from src.glossaire import GLOSSAIRE, glossaire_texte


def _colonnes():
    with sqlite3.connect(config.BASE) as con:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {t: [c[1] for c in con.execute(f"PRAGMA table_info({t})")] for t in tables}


def test_toutes_tables_et_colonnes_decrites():
    reel = _colonnes()
    assert set(DESCRIPTIONS) == set(reel)
    for t, cols in reel.items():
        assert DESCRIPTIONS[t]["description"].strip(), t
        assert set(DESCRIPTIONS[t]["colonnes"]) == set(cols), t
        assert all(v.strip() for v in DESCRIPTIONS[t]["colonnes"].values()), t


def test_decrire_schema():
    s = decrire_schema(config.BASE)
    assert "valeur_verte(" in s and "effet_pct REAL" in s and "--" in s


def test_glossaire():
    termes = " ".join(g["terme"].lower() for g in GLOSSAIRE)
    for mot in ("décote", "passoire", "tension", "taux de rapprochement"):
        assert mot in termes
    reel = _colonnes()
    for g in GLOSSAIRE:
        assert g["definition"].strip()
        assert set(g["tables"]) <= set(reel), g["terme"]
    assert "passoire" in glossaire_texte().lower()


def test_schema_liste_les_indicateurs():
    """Le modèle doit connaître les identifiants exacts des indicateurs pour ne pas en inventer."""
    s = decrire_schema(config.BASE)
    assert "'offres_data_pdl'" in s and "'evol_data_france'" in s
    assert "Évolution des offres data depuis 2021T4 – France (%)" in s
    assert "'valeur_verte_maison_G_pct'" in s and "'part_fg_region_pct'" in s
