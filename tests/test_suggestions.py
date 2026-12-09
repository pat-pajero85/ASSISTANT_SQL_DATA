from src import config
from src.dictionnaire import DESCRIPTIONS
from src.execution import executer
from src.garde_fous import valider_sql
from src.suggestions import SUGGESTIONS, repondre_suggestion


def test_six_suggestions():
    assert len(SUGGESTIONS) == 6
    assert [s["theme"] for s in SUGGESTIONS].count("emploi") == 3


def test_executables():
    for s in SUGGESTIONS:
        assert len(executer(valider_sql(s["sql"], set(DESCRIPTIONS)), config.BASE)) > 0, s["question"]


def test_repondre_suggestion():
    r = repondre_suggestion(0, config.BASE)
    assert r.statut == "ok" and r.donnees is not None and len(r.donnees) > 0
    assert r.explication and r.tokens == 0
