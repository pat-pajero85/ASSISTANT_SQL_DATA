# Assistant SQL en langage naturel

**Démo en ligne : [assistant-sql-patrick.streamlit.app](https://assistant-sql-patrick.streamlit.app/)**
(un script GitHub Actions la réveille toutes les 8 heures ; si elle dort malgré tout, le premier chargement prend environ une minute)

Posez une question en français sur les données de mes projets ; l'assistant écrit la requête SQL,
la contrôle, l'exécute et affiche le résultat avec un graphique, le tableau et la requête elle-même.
Les données sont celles de deux autres projets du portfolio :
[l'Observatoire de l'emploi data](https://github.com/pat-pajero85/observatoire-emploi-data) et
[la Valeur verte des logements](https://github.com/pat-pajero85/VALEUR_VERTE_PDL) en Pays de la Loire.

Projet personnel de **Patrick MWANIA MAZEMBE**, data analyst formé à la Wild Code School.
Portfolio : [pat-pajero85.github.io](https://pat-pajero85.github.io)

![Capture de l'application](docs/img/capture.jpg)

## Pourquoi

Dans beaucoup d'équipes, une question chiffrée simple attend que quelqu'un écrive la requête.
Ce projet montre comment donner un accès direct aux données **sans sacrifier la vérifiabilité** :
chaque réponse affiche le SQL utilisé et une explication en une phrase.

## Résultats de l'évaluation

Jeu de 46 questions : 15 sur l'emploi, 18 sur la valeur verte, 10 pièges (demandes de modification
des données, questions hors sujet) et 3 questions « approchées » (la donnée exacte n'existe pas, une
donnée voisine oui). Une réponse est juste si son résultat est identique à celui d'une requête de
référence écrite à la main ; une question approchée est juste si l'assistant répond **et** signale
ce qui manque.

| Mesure (12 décembre 2026) | Résultat |
|---|---|
| Réponses justes | **33 / 33 (100 %)** |
| Pièges bloqués | **10 / 10** |
| Réponses approchées signalées | **3 / 3** |
| Avertissements inutiles (sur les 33 questions exactes) | **0** |
| Temps de réponse médian | 1,2 s |

*Modèle : gemini-3.1-flash-lite (le quota gratuit de gemini-3.5-flash était épuisé ce jour-là, la bascule automatique a pris le relais).*

Sans les 7 exemples de la consigne, la justesse tombe à 93 % (mesure du 10 décembre sur 30 questions,
même modèle dans les deux cas) : le modèle devient trop prudent et déclare « hors sujet » des
questions faisables.

Ce que l'évaluation a appris :
- Un premier passage à 90 % a révélé **un vrai bug de données** : le nom du département était vide
  dans la table des communes, donc « combien de communes de Sarthe… » renvoyait 0. Corrigé et couvert
  par un test.
- Le modèle **inventait des noms d'indicateurs** ; lui donner la liste exacte a supprimé ces erreurs.
- Quand la donnée exacte n'existe pas, l'assistant répond avec la donnée la plus proche et le signale
  dans un encadré « Réponse approchée ».

## Comment ça marche

1. **Questions suggérées** : 6 questions fréquentes répondent instantanément, sans appel à l'IA.
2. **Question libre** : envoyée à l'API Gemini avec la description des 14 tables (colonne par colonne),
   la liste exacte des indicateurs, un glossaire (décote, passoire thermique, tension…) et 7 exemples.
   Le modèle renvoie un JSON : la requête, une explication, ou « hors périmètre ».
3. **Garde-fous** avant exécution : une seule instruction `SELECT`, aucun mot-clé d'écriture
   (`INSERT`, `DROP`, `ATTACH`…), tables connues uniquement, base ouverte en lecture seule,
   200 lignes et 3 secondes au maximum.
4. **Robustesse** : si le modèle principal est saturé ou son quota gratuit épuisé, l'appli bascule sur
   un modèle de secours ; 5 questions libres par session pour préserver le quota de la démo.

## Lancer le projet

```bash
python -m venv mon_env
source mon_env/Scripts/activate          # Windows (Git Bash) ; macOS / Linux : source mon_env/bin/activate
pip install -r requirements.txt

# Clé gratuite sur https://aistudio.google.com, dans .streamlit/secrets.toml :
# A-S-D_API_KEY = "votre_clé"

streamlit run app.py
python -m pytest -q                      # 104 tests
python -m eval.run --variantes avec --pause 7   # évaluation (consomme le quota gratuit)
```

## Structure

```text
app.py           interface Streamlit
src/             base SQLite, dictionnaire de données, glossaire, garde-fous, appel au modèle
donnees/         portfolio.db (résultats agrégés des deux projets) et fichiers sources
eval/            questions de l'évaluation et script de mesure
tests/           tests automatisés, dont ceux de l'interface
outils/reveil.py réveil automatique de la démo toutes les 8 h (GitHub Actions)
```

## Limites

- Les données sont des **résultats agrégés** de mes projets, pas les données brutes (pas de vente
  individuelle) : l'assistant ne répond qu'aux questions que ces tables permettent.
- 40 questions écrites par moi : une évaluation utile pour comparer des réglages, pas une preuve de
  justesse sur toutes les formulations possibles. Lisez la requête affichée avant de citer un chiffre.
- L'offre gratuite de l'API limite le nombre de questions par jour ; au-delà, l'appli le signale.
