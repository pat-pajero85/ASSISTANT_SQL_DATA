"""Liste les modèles Gemini utilisables avec la clé configurée.

Usage : python -m src.modeles
"""
from src.cle import lire_cle
from src.llm import creer_client


def main():
    cle = lire_cle()
    if not cle:
        raise SystemExit("Clé introuvable : vérifiez .streamlit/secrets.toml")
    client = creer_client(cle)
    for m in client.models.list():
        actions = getattr(m, "supported_actions", None) or []
        if "generateContent" in actions and "flash" in m.name.lower():
            print(m.name)


if __name__ == "__main__":
    main()
