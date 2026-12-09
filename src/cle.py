"""Lecture de la clé API Gemini (jamais stockée dans le dépôt)."""
import os
import tomllib
from pathlib import Path

from src import config

FICHIER_SECRETS = config.RACINE / ".streamlit" / "secrets.toml"


def lire_cle(fichier: Path = FICHIER_SECRETS) -> str | None:
    cle = os.environ.get("GEMINI_API_KEY")
    if cle:
        return cle
    try:
        secrets = tomllib.loads(Path(fichier).read_text(encoding="utf-8"))
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        return None
    return secrets.get(config.NOM_SECRET_CLE) or secrets.get("GEMINI_API_KEY")
