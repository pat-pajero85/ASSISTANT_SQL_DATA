"""Appel à l'API Gemini : construction du prompt et lecture de la réponse JSON."""
import json
import re
import time
from dataclasses import dataclass

from google import genai
from google.genai import errors, types

from src.exemples import EXEMPLES

STATUTS = {"ok", "hors_perimetre"}
SCHEMA_REPONSE = {
    "type": "OBJECT",
    "properties": {
        "statut": {"type": "STRING", "enum": ["ok", "hors_perimetre"]},
        "sql": {"type": "STRING"},
        "explication": {"type": "STRING"},
        "limite": {"type": "STRING"},
    },
    "required": ["statut", "sql", "explication"],
}

CONSIGNES = """Tu es un assistant qui traduit des questions en français en une requête SQLite.
Règles :
- Réponds uniquement avec un objet JSON : {"statut": "ok" ou "hors_perimetre", "sql": "...", "explication": "...", "limite": "..."}.
- "sql" : une seule requête SELECT (ou WITH … SELECT) compatible SQLite, sur les tables décrites ci-dessous uniquement.
- "explication" : une ou deux phrases simples en français, pour une personne qui ne connaît pas le SQL, qui disent ce que fait la requête.
- Si la question ne peut pas être traitée avec ces tables (autre sujet, autre région, données absentes), réponds "statut": "hors_perimetre", "sql": "" et explique en une phrase ce que tu sais faire.
- N'utilise "hors_perimetre" que si aucune table ne contient de donnée proche. Exemple : les offres d'un métier précis dans un département n'existent pas, mais les offres data du département (offres_par_departement) et celles du métier dans la région (metiers_data) existent : réponds avec l'une d'elles et remplis "limite".
- "limite" : laisse-le vide ("") quand les tables répondent exactement à la question. Si la donnée demandée n'existe pas telle quelle mais qu'une donnée proche aide (un écart en % au lieu d'un prix en €, le département au lieu de la commune, tous les métiers data au lieu d'un seul…), réponds avec la donnée proche et écris dans "limite" une phrase qui dit ce qui manque et ce que tu donnes à la place, par exemple : "Je n'ai pas l'écart de prix commune par commune ; voici celui du département."
- Ne modifie jamais les données. N'invente ni table ni colonne.
- Les codes de département sont du texte ('44', '49', '53', '72', '85').
- Prix au m² : d'un département sans type de bien précisé → departements_dpe (tous logements confondus) ; d'une maison ou d'un appartement dans un département ou la région → prix_type_bien ; évolution dans le temps → prix_annee ; selon l'étiquette DPE → prix_etiquette ; par commune → communes_dpe (tous types de biens confondus).
- Pour un prix en € au m² selon l'étiquette DPE, lis prix_etiquette (code_departement 'Total' pour la région) et précise dans l'explication qu'il s'agit d'un prix observé, qui ne compare pas des logements identiques ; pour l'effet propre de l'étiquette, c'est valeur_verte.
- Pour les écarts de prix, ne garde que les lignes publiables (affiche = 1) sauf si la question demande l'effectif.
- Pour un chiffre clé déjà calculé (total régional d'offres, évolution en %, part de CDI, part de passoires de la région, valeur verte globale…), lis d'abord les tables indicateurs_emploi ou indicateurs_valeur_verte plutôt que de le recalculer.
- Sélectionne des colonnes lisibles (noms plutôt que codes) et trie les résultats de façon utile."""


@dataclass
class ReponseLLM:
    statut: str
    sql: str
    explication: str
    tokens_entree: int
    tokens_sortie: int
    duree_ms: int
    modele: str = ""
    limite: str = ""


class QuotaEpuise(Exception):
    pass


class ReponseInvalide(Exception):
    pass


class ServiceIndisponible(Exception):
    pass


def construire_prompt(question: str, schema: str, glossaire: str, avec_exemples: bool = True,
                      erreur_precedente: str | None = None) -> str:
    parties = [CONSIGNES, "## Tables disponibles\n" + schema, "## Glossaire\n" + glossaire]
    if avec_exemples:
        ex = "\n\n".join(
            f"Question : {e['question']}\n" + json.dumps(
                {"statut": "ok", "sql": e["sql"], "explication": e["explication"],
                 "limite": e.get("limite", "")}, ensure_ascii=False)
            for e in EXEMPLES)
        parties.append("## Exemples\n" + ex)
    if erreur_precedente:
        parties.append("## Ta requête précédente a échoué\n" + erreur_precedente
                       + "\nCorrige-la.")
    parties.append(f"## Question\n{question}")
    return "\n\n".join(parties)


def _decoder(texte: str) -> dict:
    texte = (texte or "").strip()
    bloc = re.search(r"\{.*\}", texte, re.S)
    try:
        donnees = json.loads(bloc.group(0) if bloc else texte)
    except (json.JSONDecodeError, AttributeError) as e:
        raise ReponseInvalide("Réponse du modèle illisible.") from e
    if not isinstance(donnees, dict) or not {"statut", "sql", "explication"} <= set(donnees):
        raise ReponseInvalide("Réponse du modèle incomplète.")
    if donnees["statut"] not in STATUTS:
        raise ReponseInvalide(f"Statut inconnu : {donnees['statut']}.")
    return donnees


def demander(prompt: str, client, modele: str) -> ReponseLLM:
    debut = time.monotonic()
    reflexion = types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW)
    rep = None
    for essai in (reflexion, None):
        try:
            rep = client.models.generate_content(
                model=modele, contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0, response_mime_type="application/json",
                    response_schema=SCHEMA_REPONSE, thinking_config=essai))
            break
        except errors.ClientError as e:
            if e.code == 429:
                raise QuotaEpuise("Quota gratuit de l'API Gemini atteint.") from e
            if e.code == 400 and essai is not None and "think" in str(e).lower():
                continue  # modèle qui n'accepte pas le réglage de réflexion
            raise
        except errors.ServerError as e:
            raise ServiceIndisponible("Modèle momentanément saturé.") from e
    d = _decoder(rep.text)
    usage = getattr(rep, "usage_metadata", None)
    return ReponseLLM(statut=d["statut"], sql=d["sql"] or "", explication=d["explication"] or "",
                      tokens_entree=getattr(usage, "prompt_token_count", 0) or 0,
                      tokens_sortie=getattr(usage, "candidates_token_count", 0) or 0,
                      duree_ms=int((time.monotonic() - debut) * 1000), modele=modele,
                      limite=(d.get("limite") or "").strip())


def creer_client(cle: str):
    return genai.Client(api_key=cle)
