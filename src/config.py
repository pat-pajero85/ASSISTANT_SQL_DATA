"""Paramètres de l'assistant SQL."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCES = RACINE / "donnees" / "sources"
BASE = RACINE / "donnees" / "portfolio.db"

MODELE_DEFAUT = "gemini-3.5-flash"   # plus rapide que 3.8 lors de l'évaluation du 09/12/2026
MODELES_SECOURS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash"]  # saturation (503) ou quota épuisé (429)
LIMITE_LIGNES = 200
DELAI_S = 3
QUESTIONS_PAR_SESSION = 5
URL_GITHUB = "https://github.com/pat-pajero85/ASSISTANT_SQL_DATA"

NOMS_DEPARTEMENTS = {"44": "Loire-Atlantique", "49": "Maine-et-Loire", "53": "Mayenne",
                     "72": "Sarthe", "85": "Vendée", "Total": "Pays de la Loire"}
NOM_SECRET_CLE = "A-S-D_API_KEY"   # nom de la clé dans .streamlit/secrets.toml et les secrets Streamlit
