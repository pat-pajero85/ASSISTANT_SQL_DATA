"""Chaîne complète : question → Gemini → contrôle → exécution → résultat."""
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src import config
from src.dictionnaire import DESCRIPTIONS, decrire_schema
from src.execution import DelaiDepasse, executer
from src.garde_fous import RequeteRefusee, valider_sql
from src.glossaire import glossaire_texte
from google.genai import errors

from src.llm import (QuotaEpuise, ReponseInvalide, ServiceIndisponible,
                     construire_prompt, demander)

MESSAGES = {
    "quota": "Le quota gratuit de l'IA est atteint pour le moment. Les questions suggérées restent disponibles, réessayez dans une minute pour une question libre.",
    "vide": "La requête est valide, mais aucune donnée ne correspond à la question.",
    "illisible": "L'IA a renvoyé une réponse inutilisable. Reformulez la question ou essayez une question suggérée.",
    "indisponible": "Le service d'IA est momentanément saturé. Réessayez dans quelques instants ; les questions suggérées restent disponibles.",
    "api": "Le service d'IA a renvoyé une erreur. Réessayez ou essayez une question suggérée.",
    "echec": "Je n'ai pas réussi à écrire une requête correcte pour cette question. Reformulez-la ou essayez une question suggérée.",
}


@dataclass
class Resultat:
    statut: str  # ok, vide, hors_perimetre, refusee, erreur, quota, indisponible
    question: str
    sql: str = ""
    explication: str = ""
    donnees: pd.DataFrame | None = None
    message: str = ""
    duree_ms: int = 0
    tokens: int = 0
    modele: str = ""
    limite: str = ""   # ce que les données ne permettent pas de dire exactement (réponse approchée)


def _demander_avec_secours(prompt, client, modele):
    """Essaie le modèle principal puis les modèles de secours s'il est saturé
    ou si son quota gratuit est épuisé (les quotas sont propres à chaque modèle)."""
    modeles = [modele] + [m for m in config.MODELES_SECOURS if m != modele]
    for i, m in enumerate(modeles):
        try:
            return demander(prompt, client, m)
        except (ServiceIndisponible, QuotaEpuise):
            if i == len(modeles) - 1:
                raise


def repondre(question: str, client, modele: str, chemin_db: Path,
             avec_exemples: bool = True) -> Resultat:
    debut = time.monotonic()
    res = Resultat(statut="erreur", question=question)
    schema, glossaire = decrire_schema(chemin_db), glossaire_texte()
    erreur = None

    def fin(statut, message=""):
        res.statut, res.message = statut, message or res.message
        res.duree_ms = int((time.monotonic() - debut) * 1000)
        return res

    for essai in range(2):
        prompt = construire_prompt(question, schema, glossaire, avec_exemples, erreur)
        try:
            rep = _demander_avec_secours(prompt, client, modele)
        except QuotaEpuise:
            return fin("quota", MESSAGES["quota"])
        except ServiceIndisponible:
            return fin("indisponible", MESSAGES["indisponible"])
        except ReponseInvalide:
            return fin("erreur", MESSAGES["illisible"])
        except errors.APIError:
            return fin("erreur", MESSAGES["api"])
        res.tokens += rep.tokens_entree + rep.tokens_sortie
        res.modele = rep.modele
        res.explication = rep.explication
        res.limite = rep.limite
        if rep.statut == "hors_perimetre":
            res.sql = ""
            return fin("hors_perimetre")
        try:
            res.sql = valider_sql(rep.sql, set(DESCRIPTIONS))
        except RequeteRefusee as e:
            res.sql = rep.sql
            return fin("refusee", f"Requête bloquée par les garde-fous : {e}")
        try:
            df = executer(res.sql, chemin_db, config.DELAI_S)
        except DelaiDepasse:
            return fin("erreur", f"La requête a pris trop de temps (plus de {config.DELAI_S:g} s).")
        except sqlite3.Error as e:
            erreur = f"{res.sql}\n-> {e}"
            continue
        res.donnees = df
        return fin("ok") if len(df) else fin("vide", MESSAGES["vide"])
    return fin("erreur", MESSAGES["echec"])
