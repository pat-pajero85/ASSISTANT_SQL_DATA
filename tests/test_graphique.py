import pandas as pd

from src.graphique import choisir_graphique


def test_vide():
    assert choisir_graphique(pd.DataFrame()) is None
    assert choisir_graphique(None) is None


def test_courbe_periode():
    df = pd.DataFrame({"periode": ["2024T1", "2024T2"], "offres_data": [10, 12]})
    assert choisir_graphique(df) == {"type": "courbe", "x": "periode", "y": "offres_data"}


def test_barres():
    df = pd.DataFrame({"etiquette": list("ABC"), "effet_pct": [13.4, 8.9, 4.6], "n": [1, 2, 3]})
    assert choisir_graphique(df) == {"type": "barres", "x": "etiquette", "y": "effet_pct", "horizontal": False}


def test_une_colonne_ou_trop_de_lignes():
    assert choisir_graphique(pd.DataFrame({"a": [1, 2]})) is None
    df = pd.DataFrame({"nom": [str(i) for i in range(40)], "v": range(40)})
    assert choisir_graphique(df) is None


def test_une_seule_ligne():
    assert choisir_graphique(pd.DataFrame({"metier": ["x"], "offres": [3]})) is None


def test_barres_horizontales_si_libelles_longs():
    courts = pd.DataFrame({"etiquette": list("ABC"), "effet_pct": [13.4, 8.9, 4.6]})
    longs = pd.DataFrame({"metier": ["Data engineer", "Chargé d'études socio-économiques"], "offres": [550, 350]})
    assert choisir_graphique(courts)["horizontal"] is False
    assert choisir_graphique(longs)["horizontal"] is True
