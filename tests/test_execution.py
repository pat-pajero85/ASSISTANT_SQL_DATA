import sqlite3

import pytest

from src import config
from src.execution import DelaiDepasse, executer


def test_requete_simple():
    df = executer("SELECT etiquette, effet_pct FROM valeur_verte WHERE type_bien='Maison'", config.BASE)
    assert len(df) == 7 and list(df.columns) == ["etiquette", "effet_pct"]


def test_ecriture_impossible():
    with pytest.raises(sqlite3.OperationalError):
        executer("DELETE FROM valeur_verte", config.BASE)
    assert len(executer("SELECT * FROM valeur_verte", config.BASE)) == 14


def test_delai_depasse():
    sql = "SELECT COUNT(*) FROM communes_dpe a, communes_dpe b, communes_dpe c"
    with pytest.raises(DelaiDepasse):
        executer(sql, config.BASE, delai_s=0.2)


def test_chemin_avec_espaces_et_accents(tmp_path):
    import shutil
    dossier = tmp_path / "Propriétaire" / "JOBS DATA"
    dossier.mkdir(parents=True)
    copie = dossier / "portfolio.db"
    shutil.copy(config.BASE, copie)
    assert len(executer("SELECT * FROM valeur_verte", copie)) == 14
