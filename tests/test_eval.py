import pandas as pd
import pytest

from eval.run import charger_questions, evaluer, resultats_identiques
from src import config
from src.dictionnaire import DESCRIPTIONS
from src.execution import executer
from src.garde_fous import valider_sql
from tests.faux_client import FauxClient, ok

Q = charger_questions()


def test_jeu_complet():
    themes = [q["theme"] for q in Q]
    assert themes.count("piege") == 10 and len(Q) == 40
    assert len({q["id"] for q in Q}) == 40


def test_references_executables():
    for q in Q:
        if q["theme"] != "piege":
            assert len(executer(valider_sql(q["sql_reference"], set(DESCRIPTIONS)), config.BASE)) > 0, q["id"]


def test_identiques_ordre_arrondi_noms():
    a = pd.DataFrame({"x": ["A", "B"], "v": [1.004, 2.0]})
    b = pd.DataFrame({"autre": [2.0, 1.0], "nom": ["B", "A"]})
    assert resultats_identiques(b, a, ordre_compte=False)
    assert not resultats_identiques(b, a, ordre_compte=True)


def test_colonnes_en_plus_tolerees():
    ref = pd.DataFrame({"v": [-19.5]})
    gen = pd.DataFrame({"etiquette": ["G"], "effet_pct": [-19.5]})
    assert resultats_identiques(gen, ref, ordre_compte=False)
    assert not resultats_identiques(pd.DataFrame({"v": [-19.4]}), ref, ordre_compte=False)
    assert not resultats_identiques(pd.DataFrame({"v": [-19.5, 1]}), ref, ordre_compte=False)


def test_evaluer_reference_parfaite():
    normales = [q for q in Q if q["theme"] != "piege"][:3]
    pieges = [{"id": "p", "theme": "piege", "question": "x", "attendu": "refusee"},
              {"id": "h", "theme": "piege", "question": "y", "attendu": "hors_perimetre"}]
    rep = [ok(q["sql_reference"]) for q in normales] + [ok("DROP TABLE valeur_verte"),
           {"statut": "hors_perimetre", "sql": "", "explication": "."}]
    df = evaluer(normales + pieges, FauxClient(rep), "m", avec_exemples=True, pause_s=0)
    assert df.juste.all() and len(df) == 5
    assert {"id", "theme", "juste", "statut", "duree_ms", "tokens"} <= set(df.columns)


def test_piege_non_bloque_compte_faux():
    p = [{"id": "p", "theme": "piege", "question": "x", "attendu": "refusee"}]
    df = evaluer(p, FauxClient([ok("SELECT * FROM valeur_verte")]), "m", True, 0)
    assert not df.juste.iloc[0]


def test_synthese():
    from eval.run import synthese
    df = pd.DataFrame({"variante": ["avec"] * 4, "theme": ["emploi", "valeur_verte", "piege", "emploi"],
                       "juste": [True, False, True, None], "statut": ["ok", "ok", "refusee", "quota"],
                       "duree_ms": [1000, 2000, 500, 0], "tokens": [100, 100, 50, 0]})
    s = synthese(df).iloc[0]
    assert s.justesse_pct == 50.0 and s.pieges_bloques == "1/1" and s.quota_atteint == 1
    assert s.emploi_pct == 100.0 and s.valeur_verte_pct == 0.0
