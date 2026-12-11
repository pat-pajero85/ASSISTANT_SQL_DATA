"""Garde la démo Streamlit éveillée : ouvre l'appli et clique sur le bouton de réveil si elle dort.

Lancé toutes les 8 heures par GitHub Actions (.github/workflows/reveil.yml).
Usage local : python outils/reveil.py [URL]
"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = "https://assistant-sql-patrick.streamlit.app/"
BOUTON = "Yes, get this app back up"


def reveiller(url: str = URL, attente_ms: int = 120_000, canal: str | None = None) -> str:
    """Renvoie 'eveillee' ou 'reveillee' ; lève RuntimeError si l'appli ne redémarre pas.

    canal="chrome" utilise le Google Chrome déjà installé (machines GitHub) au lieu de
    télécharger Chromium."""
    with sync_playwright() as p:
        navigateur = p.chromium.launch(channel=canal) if canal else p.chromium.launch()
        page = navigateur.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(5_000)
        bouton = page.get_by_role("button", name=BOUTON)
        if bouton.count() == 0:
            navigateur.close()
            return "eveillee"
        bouton.first.click()
        try:
            bouton.first.wait_for(state="detached", timeout=attente_ms)
        except Exception as e:
            navigateur.close()
            raise RuntimeError("L'appli ne s'est pas réveillée à temps.") from e
        navigateur.close()
        return "reveillee"


if __name__ == "__main__":
    etat = reveiller(sys.argv[1] if len(sys.argv) > 1 else URL, canal=os.environ.get("REVEIL_CANAL"))
    print({"eveillee": "L'appli était déjà éveillée.", "reveillee": "L'appli dormait : réveillée."}[etat])
