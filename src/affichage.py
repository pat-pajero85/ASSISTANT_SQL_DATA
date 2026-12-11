"""Présentation des résultats : libellés français des colonnes et nombres au format français."""
import re

import pandas as pd

ESPACE = "\u00a0"   # espace insécable (la fine U+202F est invisible dans certaines polices)
MOINS = "−"         # vrai signe moins typographique

LIBELLES = {
    "code_departement": "Code département", "nom_departement": "Département",
    "offres_data": "Offres data (12 mois)", "offres_tous_metiers": "Offres tous métiers (12 mois)",
    "part_data_pour_mille": "Offres data pour 1 000 offres",
    "part_des_offres_data_regionales_pct": "Part des offres data de la région (%)",
    "territoire": "Code territoire", "territoire_libelle": "Territoire", "periode": "Trimestre",
    "indice_offres_data": "Indice offres data (base 100 fin 2021)",
    "indice_tous_metiers": "Indice tous métiers (base 100 fin 2021)",
    "code_rome": "Code ROME", "metier": "Métier",
    "offres_12m_pdl": "Offres (12 mois, région)", "demandeurs_pdl": "Demandeurs d'emploi (région)",
    "demandeurs_par_offre_pdl": "Demandeurs par offre (région)",
    "offres_12m_france": "Offres (12 mois, France)", "demandeurs_france": "Demandeurs d'emploi (France)",
    "demandeurs_par_offre_france": "Demandeurs par offre (France)",
    "tension_pdl": "Tension (région, 1 à 5)", "tension_france": "Tension (France, 1 à 5)",
    "couverture_profil_pct": "Compétences couvertes (%)", "competences_a_acquerir": "Compétences à acquérir",
    "competence": "Compétence", "couvert": "Couverte", "dans_mon_profil": "Dans mon profil",
    "indicateur": "Indicateur", "libelle": "Libellé", "valeur": "Valeur",
    "type_bien": "Type de bien", "etiquette": "Étiquette DPE", "effet_pct": "Écart de prix (%)",
    "ic_bas_pct": "Borne basse (%)", "ic_haut_pct": "Borne haute (%)", "n": "Ventes",
    "affiche": "Publiable", "code_commune": "Code commune", "nom_commune": "Commune",
    "prix_m2_median": "Prix médian (€/m²)", "n_ventes": "Ventes", "n_dpe": "DPE",
    "part_fg_pct": "Passoires F ou G (%)", "part_g_pct": "Logements G (%)",
    "annee": "Année", "surface_mediane": "Surface médiane (m²)",
    "lat_commune": "Latitude", "lon_commune": "Longitude", "lieu": "Lieu",
    "ventes": "Ventes étudiées", "adresse": "Rapprochées par adresse",
    "proximite": "Rapprochées par proximité", "ambigues": "Écartées (ambiguës)",
    "sans_dpe": "Sans DPE", "taux_pct": "Taux de rapprochement (%)",
}

FONCTIONS = {"COUNT": "Nombre", "SUM": "Total", "AVG": "Moyenne", "MIN": "Minimum", "MAX": "Maximum"}
COLONNES_SANS_SEPARATEUR = ("periode", "trimestre", "annee", "date")


def libelle(colonne: str) -> str:
    """Libellé français d'une colonne de résultat."""
    if colonne in LIBELLES:
        return LIBELLES[colonne]
    calcul = re.fullmatch(r"\s*(\w+)\s*\(\s*(.*?)\s*\)\s*", colonne)
    if calcul and calcul.group(1).upper() in FONCTIONS:
        nom = FONCTIONS[calcul.group(1).upper()]
        interieur = calcul.group(2)
        if interieur in ("*", "") or nom == "Nombre":
            return "Nombre"
        return f"{nom} : {libelle(interieur.split('.')[-1])}"
    if " " in colonne or not re.fullmatch(r"[\w]+", colonne):
        return colonne                       # alias déjà rédigé par l'IA : on le garde
    pourcentage = colonne.endswith("_pct")
    texte = colonne.removesuffix("_pct").replace("_", " ").strip()
    texte = texte[:1].upper() + texte[1:]
    return f"{texte} (%)" if pourcentage else texte


def nombre_fr(v) -> str:
    """1680 -> '1 680' ; -19.5 -> '−19,5' ; au plus deux décimales."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if float(v).is_integer():
        texte = f"{abs(v):,.0f}"
    else:
        texte = f"{abs(v):,.2f}".rstrip("0").rstrip(".")
    texte = texte.replace(",", ESPACE).replace(".", ",")
    return (MOINS if v < 0 else "") + texte


def libelles_uniques(colonnes) -> dict[str, str]:
    """Libellé de chaque colonne ; en cas de doublon, le nom d'origine est ajouté entre parenthèses."""
    bruts = {c: libelle(c) for c in colonnes}
    doublons = {l for l in bruts.values() if list(bruts.values()).count(l) > 1}
    return {c: (f"{l} ({c})" if l in doublons else l) for c, l in bruts.items()}


def tableau(df: pd.DataFrame):
    """Copie du résultat avec libellés français, nombres formatés (le tri reste numérique)."""
    noms = libelles_uniques(df.columns)
    a_formater = [noms[c] for c in df.columns
                  if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
                  and c.lower() not in COLONNES_SANS_SEPARATEUR]
    copie = df.rename(columns=noms)
    return copie.style.format(nombre_fr, subset=a_formater, na_rep="")


# Convention française pour les graphiques Altair (séparateurs et signe moins).
LOCALE_FR = {"number": {"decimal": ",", "thousands": ESPACE, "grouping": [3],
                        "currency": ["", " €"], "minus": MOINS}}
