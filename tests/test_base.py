import sqlite3

from src import config
from src.base import TABLES_SOURCES, construire_base


def test_construire_base(tmp_path):
    cible = tmp_path / "p.db"
    comptes = construire_base(config.SOURCES, cible)
    assert len(comptes) == 14 and all(n > 0 for n in comptes.values())
    with sqlite3.connect(cible) as con:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert tables == set(TABLES_SOURCES)
        g = con.execute("SELECT effet_pct FROM valeur_verte WHERE type_bien='Maison' AND etiquette='G'").fetchone()
        assert g[0] == -19.5
        assert con.execute("SELECT COUNT(*) FROM metiers_data WHERE metier='Data analyst'").fetchone()[0] == 1


def test_noms_departements(tmp_path):
    cible = tmp_path / "p.db"
    construire_base(config.SOURCES, cible)
    with sqlite3.connect(cible) as con:
        for t in ("valeur_verte_departement", "rapprochement", "offres_par_departement", "departements_dpe"):
            cols = [c[1] for c in con.execute(f"PRAGMA table_info({t})")]
            assert "nom_departement" in cols and "code_departement" in cols, t
        assert con.execute("SELECT nom_departement FROM rapprochement WHERE code_departement='Total'").fetchone()[0] == "Pays de la Loire"
        assert con.execute("SELECT typeof(code_departement) FROM valeur_verte_departement LIMIT 1").fetchone()[0] == "text"


def test_noms_departements_remplis_partout(tmp_path):
    """Aucune table ne doit avoir de nom de département vide (bug : communes_dpe lu en entier)."""
    cible = tmp_path / "p.db"
    construire_base(config.SOURCES, cible)
    with sqlite3.connect(cible) as con:
        for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            cols = [c[1] for c in con.execute(f"PRAGMA table_info({t})")]
            if "code_departement" not in cols:
                continue
            assert con.execute(f"SELECT typeof(code_departement) FROM {t} LIMIT 1").fetchone()[0] == "text", t
            vides = con.execute(f"SELECT COUNT(*) FROM {t} WHERE nom_departement IS NULL").fetchone()[0]
            assert vides == 0, t
        n = con.execute("SELECT COUNT(*) FROM communes_dpe WHERE nom_departement = 'Sarthe' AND part_fg_pct > 20").fetchone()[0]
        assert n == 96



def test_prix_par_etiquette(tmp_path):
    cible = tmp_path / "p.db"
    construire_base(config.SOURCES, cible)
    with sqlite3.connect(cible) as con:
        prix = con.execute("SELECT prix_m2_median FROM prix_etiquette WHERE nom_departement = 'Mayenne' "
                           "AND type_bien = 'Maison' AND etiquette = 'A'").fetchone()[0]
        assert prix == 2131
        region = con.execute("SELECT COUNT(*) FROM prix_etiquette WHERE code_departement = 'Total'").fetchone()[0]
        assert region == 14



def test_prix_par_type_et_annee(tmp_path):
    cible = tmp_path / "p.db"
    construire_base(config.SOURCES, cible)
    with sqlite3.connect(cible) as con:
        assert con.execute("SELECT prix_m2_median FROM prix_type_bien WHERE nom_departement = 'Sarthe' "
                           "AND type_bien = 'Maison'").fetchone()[0] == 1587
        annees = [r[0] for r in con.execute("SELECT annee FROM prix_annee WHERE code_departement = 'Total' "
                                             "AND type_bien = 'Maison' ORDER BY annee")]
        assert annees == [2021, 2022, 2023, 2024, 2025]
        # Prix arrondis à l'euro partout (plus de 1 630,95)
        for t in ("departements_dpe", "communes_dpe", "prix_etiquette", "prix_type_bien", "prix_annee"):
            assert con.execute(f"SELECT COUNT(*) FROM {t} WHERE prix_m2_median <> ROUND(prix_m2_median)").fetchone()[0] == 0, t
