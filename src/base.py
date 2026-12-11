"""Construit la base SQLite du portfolio à partir des CSV publiés.

Usage : python -m src.base
"""
import sqlite3
from pathlib import Path

import pandas as pd

from src import config

TABLES_SOURCES = {
    "offres_par_departement": "emploi_departements.csv",
    "evolution_offres": "evolution_offres.csv",
    "metiers_data": "metiers.csv",
    "competences_metiers": "savoirs_rome.csv",
    "indicateurs_emploi": "emploi_indicateurs.csv",
    "valeur_verte": "valeur_verte.csv",
    "valeur_verte_departement": "valeur_verte_departement.csv",
    "communes_dpe": "communes.csv",
    "departements_dpe": "vv_departements.csv",
    "rapprochement": "rapprochement.csv",
    "indicateurs_valeur_verte": "vv_indicateurs.csv",
    "prix_etiquette": "vv_prix_etiquette.csv",
    "prix_type_bien": "vv_prix_type.csv",
    "prix_annee": "vv_prix_annee.csv",
}
RENOMMAGES = {
    "offres_par_departement": {"code_dep": "code_departement", "departement": "nom_departement"},
    "competences_metiers": {"activite": "code_rome", "libelle": "competence"},
    "indicateurs_emploi": {"cle": "indicateur"},
    "communes_dpe": {"departement": "code_departement"},
}
TEXTE = ["code_departement", "code_commune", "territoire", "code_rome"]


def _lire(fichier: Path) -> pd.DataFrame:
    return pd.read_csv(fichier, sep=";", decimal=",", encoding="utf-8-sig",
                       dtype={c: str for c in TEXTE})


def construire_base(sources: Path, cible: Path) -> dict[str, int]:
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.unlink(missing_ok=True)
    comptes = {}
    with sqlite3.connect(cible) as con:
        for table, fichier in TABLES_SOURCES.items():
            df = _lire(sources / fichier).rename(columns=RENOMMAGES.get(table, {}))
            # Les codes renommés (ex. departement -> code_departement) n'étaient pas lus en texte.
            for c in TEXTE:
                if c in df.columns:
                    df[c] = df[c].astype("string")
            # Prix au m² arrondis à l'euro (les sources gardent parfois des centimes).
            if "prix_m2_median" in df.columns:
                df["prix_m2_median"] = df["prix_m2_median"].round(0)
            if "code_departement" in df.columns and "nom_departement" not in df.columns:
                df["nom_departement"] = df.code_departement.map(config.NOMS_DEPARTEMENTS)
            df.to_sql(table, con, index=False)
            comptes[table] = len(df)
    return comptes


def main():
    for table, n in construire_base(config.SOURCES, config.BASE).items():
        print(f"{table:28s} {n:6d} lignes")


if __name__ == "__main__":
    main()
