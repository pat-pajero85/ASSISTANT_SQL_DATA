"""Liste les modèles Gemini utilisables avec la clé configurée.

Usage : python -m src.modeles
"""
import os
import tomllib

from src import config
from src.llm import creer_client


def lire_cle() -> str:
    cle = os.environ.get("GEMINI_API_KEY")
    if cle:
        return cle
    chemin = config.RACINE / ".streamlit" / "secrets.toml"
    return tomllib.loads(chemin.read_text(encoding="utf-8"))["GEMINI_API_KEY"]


def main():
    client = creer_client(lire_cle())
    for m in client.models.list():
        actions = getattr(m, "supported_actions", None) or []
        if "generateContent" in actions and "flash" in m.name.lower():
            print(m.name)


if __name__ == "__main__":
    main()
