"""Choix automatique d'un graphique adapté au résultat."""
import pandas as pd

COLONNES_TEMPS = ("periode", "trimestre", "annee", "date")
MAX_BARRES = 30
LIBELLE_LONG = 12   # au-delà, barres horizontales pour lire les noms en entier


def choisir_graphique(df: pd.DataFrame | None) -> dict | None:
    if df is None or df.empty or len(df) < 2 or df.shape[1] < 2:
        return None
    numeriques = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    textes = [c for c in df.columns if c not in numeriques]
    if not numeriques:
        return None
    temps = [c for c in df.columns if c.lower() in COLONNES_TEMPS]
    if temps:
        y = next((c for c in numeriques if c != temps[0]), None)
        return {"type": "courbe", "x": temps[0], "y": y} if y else None
    if textes and len(df) <= MAX_BARRES:
        longueur = df[textes[0]].astype(str).str.len().max()
        return {"type": "barres", "x": textes[0], "y": numeriques[0],
                "horizontal": bool(longueur > LIBELLE_LONG)}
    return None
