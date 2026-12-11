import pandas as pd

from src.affichage import LIBELLES, libelle, nombre_fr, tableau
from src.dictionnaire import DESCRIPTIONS


def test_toutes_les_colonnes_ont_un_libelle():
    colonnes = {c for d in DESCRIPTIONS.values() for c in d["colonnes"]}
    assert colonnes <= set(LIBELLES), colonnes - set(LIBELLES)


def test_libelles_connus():
    assert libelle("offres_data") == "Offres data (12 mois)"
    assert libelle("effet_pct") == "Écart de prix (%)"
    assert libelle("nom_departement") == "Département"
    assert libelle("annee") == "Année" and libelle("surface_mediane") == "Surface médiane (m²)"


def test_libelles_des_calculs_sql():
    assert libelle("COUNT(*)") == "Nombre"
    assert libelle("count(*)") == "Nombre"
    assert libelle("AVG(effet_pct)") == "Moyenne : Écart de prix (%)"
    assert libelle("SUM(offres_data)") == "Total : Offres data (12 mois)"


def test_libelle_inconnu_rendu_lisible():
    assert libelle("nombre_communes") == "Nombre communes"
    assert libelle("ecart_moyen_pct") == "Ecart moyen (%)"
    assert libelle("Nombre de communes") == "Nombre de communes"   # alias déjà français : inchangé


def test_nombre_fr():
    assert nombre_fr(1680) == "1\u00a0680"
    assert nombre_fr(246453) == "246\u00a0453"
    assert nombre_fr(-19.5) == "−19,5"
    assert nombre_fr(2766.145833) == "2\u00a0766,15"
    assert nombre_fr(3.0) == "3"
    assert nombre_fr(0.76) == "0,76"


def test_tableau_renomme_et_formate():
    df = pd.DataFrame({"periode": ["2021T4", "2022T1"], "offres_data": [1680, 1790],
                       "code_departement": ["44", "49"], "annee": [2021, 2022]})
    styl = tableau(df)
    assert list(styl.data.columns) == ["Trimestre", "Offres data (12 mois)", "Code département", "Année"]
    html = styl.to_html()
    assert "1\u00a0680" in html
    assert "2021" in html and "2\u00a0021" not in html          # une année ne prend pas d'espace
    assert list(df.columns) == ["periode", "offres_data", "code_departement", "annee"]  # original intact


def test_tableau_libelles_en_double():
    df = pd.DataFrame({"n": [1], "n_ventes": [2]})
    assert list(tableau(df).data.columns) == ["Ventes (n)", "Ventes (n_ventes)"]
