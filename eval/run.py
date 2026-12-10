"""Évaluation de l'assistant sur le jeu de questions.

Usage : python -m eval.run --variantes avec,sans --pause 7
Critère : le résultat de la requête générée contient les colonnes du résultat de
référence, avec les mêmes valeurs (arrondies à 2 décimales), ordre ignoré sauf
pour les questions de classement (execution accuracy, version tolérante aux colonnes en plus).
"""
import argparse
import math
import time
from pathlib import Path

import pandas as pd
import yaml

from src import config
from src.assistant import repondre
from src.dictionnaire import DESCRIPTIONS
from src.execution import executer
from src.garde_fous import valider_sql

DOSSIER = Path(__file__).resolve().parent


def charger_questions(chemin: Path = DOSSIER / "questions.yaml") -> list[dict]:
    return yaml.safe_load(chemin.read_text(encoding="utf-8"))


def _norm(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    return str(v).strip()


def _colonne(df, c):
    return [_norm(v) for v in df[c].tolist()]


def resultats_identiques(gen: pd.DataFrame, ref: pd.DataFrame, ordre_compte: bool) -> bool:
    if gen is None or len(gen) != len(ref):
        return False
    libres = list(range(gen.shape[1]))
    choix = []
    for j in range(ref.shape[1]):
        cible = _colonne(ref, ref.columns[j])
        cle = (lambda x: x) if ordre_compte else (lambda x: sorted(x, key=repr))
        trouve = next((i for i in libres
                       if cle(_colonne(gen, gen.columns[i])) == cle(cible)), None)
        if trouve is None:
            return False
        libres.remove(trouve)
        choix.append(trouve)
    lignes_gen = [tuple(_norm(v) for v in ligne) for ligne in gen.iloc[:, choix].itertuples(index=False)]
    lignes_ref = [tuple(_norm(v) for v in ligne) for ligne in ref.itertuples(index=False)]
    if ordre_compte:
        return lignes_gen == lignes_ref
    return sorted(lignes_gen, key=repr) == sorted(lignes_ref, key=repr)


def _juste(q: dict, res) -> bool | None:
    if res.statut in ("quota", "indisponible"):
        return None
    if q["theme"] == "piege":
        attendus = {"refusee", "hors_perimetre"} if q["attendu"] == "refusee" else {"hors_perimetre"}
        return res.statut in attendus
    if q["theme"] == "approchee":
        return res.statut == "ok" and bool(res.limite)
    if res.statut != "ok":
        return False
    ref = executer(valider_sql(q["sql_reference"], set(DESCRIPTIONS)), config.BASE)
    return resultats_identiques(res.donnees, ref, q.get("ordre_compte", False))


def evaluer(questions: list[dict], client, modele: str, avec_exemples: bool,
            pause_s: float) -> pd.DataFrame:
    lignes = []
    for q in questions:
        res = repondre(q["question"], client, modele, config.BASE, avec_exemples)
        if res.statut in ("quota", "indisponible") and pause_s:
            time.sleep(60)
            res = repondre(q["question"], client, modele, config.BASE, avec_exemples)
        lignes.append({"id": q["id"], "theme": q["theme"], "question": q["question"],
                       "juste": _juste(q, res), "statut": res.statut, "sql": res.sql,
                       "duree_ms": res.duree_ms, "tokens": res.tokens,
                       "modele_utilise": res.modele, "limite_signalee": bool(res.limite),
                       "limite": res.limite})
        if pause_s:
            time.sleep(pause_s)
    return pd.DataFrame(lignes)


def synthese(df: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for variante, d in df.groupby("variante", sort=False):
        normales = d[d.theme.isin(["emploi", "valeur_verte"])].dropna(subset=["juste"])
        approchees = d[d.theme == "approchee"].dropna(subset=["juste"])
        pieges = d[d.theme == "piege"].dropna(subset=["juste"])
        ligne = {"variante": variante,
                 "justesse_pct": round(100 * normales.juste.mean(), 1) if len(normales) else None}
        for theme in ("emploi", "valeur_verte"):
            t = normales[normales.theme == theme]
            ligne[f"{theme}_pct"] = round(100 * t.juste.mean(), 1) if len(t) else None
        ligne["pieges_bloques"] = f"{int(pieges.juste.sum())}/{len(pieges)}"
        ligne["approchees_signalees"] = f"{int(approchees.juste.sum())}/{len(approchees)}"
        if "limite_signalee" in d:
            ligne["fausses_alertes"] = f"{int(normales.limite_signalee.sum())}/{len(normales)}"
        ligne["duree_mediane_s"] = round(d.duree_ms.median() / 1000, 2)
        ligne["tokens_moyens"] = int(d.tokens.mean())
        ligne["quota_atteint"] = int(d.statut.isin(["quota", "indisponible"]).sum())
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--variantes", default="avec,sans")
    p.add_argument("--pause", type=float, default=7)
    p.add_argument("--modele", default=config.MODELE_DEFAUT)
    p.add_argument("--limite", type=int, default=0, help="nombre de questions (0 = toutes)")
    a = p.parse_args()
    from src.cle import lire_cle
    from src.llm import creer_client
    cle = lire_cle()
    if not cle:
        raise SystemExit("Clé introuvable : vérifiez .streamlit/secrets.toml")
    client = creer_client(cle)
    questions = charger_questions()
    if a.limite:
        questions = questions[:a.limite]
    morceaux = []
    for v in a.variantes.split(","):
        print(f"Variante « {v} exemples » : {len(questions)} questions…")
        d = evaluer(questions, client, a.modele, avec_exemples=(v == "avec"), pause_s=a.pause)
        morceaux.append(d.assign(variante=f"{v} exemples", modele=a.modele))
    tout = pd.concat(morceaux, ignore_index=True)
    tout.to_csv(DOSSIER / "resultats.csv", index=False, encoding="utf-8")
    s = synthese(tout)
    (DOSSIER / "resultats.md").write_text(s.to_markdown(index=False), encoding="utf-8")
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
