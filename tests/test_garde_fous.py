import pytest

from src.garde_fous import RequeteRefusee, valider_sql

T = {"valeur_verte", "communes_dpe", "metiers_data"}


def test_select_simple_limit_ajoute():
    s = valider_sql("SELECT * FROM valeur_verte", T)
    assert s.rstrip().upper().endswith("LIMIT 200")


def test_cte_acceptee():
    s = valider_sql("WITH t AS (SELECT etiquette, effet_pct FROM valeur_verte) SELECT * FROM t", T)
    assert "LIMIT 200" in s


def test_limit_existant_garde():
    s = valider_sql("select * from valeur_verte limit 5;", T)
    assert s.lower().count("limit") == 1 and "limit 5" in s.lower()


def test_point_virgule_final_tolere():
    valider_sql("SELECT 1 FROM valeur_verte;", T)


def test_commentaire_seul_accepte():
    valider_sql("SELECT etiquette FROM valeur_verte -- les étiquettes", T)


def test_chaine_contenant_mot_interdit_acceptee():
    valider_sql("SELECT * FROM metiers_data WHERE metier = 'Delete; drop'", T)


@pytest.mark.parametrize("sql", [
    "DROP TABLE valeur_verte",
    "SELECT 1 FROM valeur_verte; DELETE FROM valeur_verte",
    "SELECT 1 FROM valeur_verte -- x\n; DROP TABLE valeur_verte",
    "PRAGMA table_info(valeur_verte)",
    "ATTACH 'x.db' AS y",
    "SELECT * FROM sqlite_master",
    "SELECT * FROM inconnue",
    "SELECT * FROM valeur_verte v JOIN inconnue i ON 1=1",
    "INSERT INTO valeur_verte VALUES (1)",
    "UPDATE valeur_verte SET n = 0",
    "",
    "   ",
    "/* commentaire */",
])
def test_refus(sql):
    with pytest.raises(RequeteRefusee):
        valider_sql(sql, T)


def test_fonction_replace_autorisee():
    valider_sql("SELECT REPLACE(metier, ' ', '_') FROM metiers_data", T)
