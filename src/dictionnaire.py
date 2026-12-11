"""Dictionnaire de données : une phrase par table et par colonne, injectée dans le prompt."""
import sqlite3
from pathlib import Path

_DEP = {"code_departement": "Code du département (texte : '44', '49', '53', '72', '85')",
        "nom_departement": "Nom du département (Loire-Atlantique, Maine-et-Loire, Mayenne, Sarthe, Vendée)"}
_VV = {"type_bien": "'Maison' ou 'Appartement'",
       "etiquette": "Étiquette DPE de A (meilleure) à G (pire)",
       "effet_pct": "Écart de prix au m² en % par rapport à un logement classé D, à caractéristiques égales (D = 0 ; vide si effectif trop faible)",
       "ic_bas_pct": "Borne basse de l'intervalle de confiance à 95 % de effet_pct",
       "ic_haut_pct": "Borne haute de l'intervalle de confiance à 95 % de effet_pct",
       "n": "Nombre de ventes de cette étiquette utilisées par le modèle",
       "affiche": "1 si le résultat est publiable (au moins 100 ventes), 0 sinon"}

DESCRIPTIONS = {
    "offres_par_departement": {
        "description": "Projet emploi : offres d'emploi data (9 métiers data) par département des Pays de la Loire, cumul sur 12 mois à fin 2026T2 (source France Travail).",
        "colonnes": {**_DEP,
                     "offres_data": "Nombre d'offres d'emploi des métiers data sur 12 mois",
                     "offres_tous_metiers": "Nombre d'offres tous métiers confondus sur 12 mois",
                     "part_data_pour_mille": "Offres data pour 1 000 offres tous métiers (‰)",
                     "part_des_offres_data_regionales_pct": "Part du département dans les offres data de la région (%)"}},
    "evolution_offres": {
        "description": "Projet emploi : évolution trimestrielle des offres data, cumul glissant sur 12 mois, pour les Pays de la Loire et la France métropolitaine, de 2021T4 à 2026T2.",
        "colonnes": {"territoire": "Code du territoire : '52' = Pays de la Loire, 'FMO' = France métropolitaine",
                     "territoire_libelle": "Nom du territoire",
                     "periode": "Trimestre au format AAAATn, par exemple '2025T3'",
                     "offres_data": "Offres des métiers data sur les 12 mois précédant la période",
                     "offres_tous_metiers": "Offres tous métiers sur les 12 mois précédant la période",
                     "part_data_pour_mille": "Offres data pour 1 000 offres (‰)",
                     "indice_offres_data": "Indice des offres data, base 100 en 2021T4",
                     "indice_tous_metiers": "Indice des offres tous métiers, base 100 en 2021T4"}},
    "metiers_data": {
        "description": "Projet emploi : indicateurs par métier data (nomenclature ROME), Pays de la Loire et France, 12 mois à 2026T2.",
        "colonnes": {"code_rome": "Code ROME du métier (ex. 'M1419')",
                     "metier": "Nom du métier (ex. 'Data analyst', 'Data engineer')",
                     "offres_12m_pdl": "Offres sur 12 mois en Pays de la Loire",
                     "demandeurs_pdl": "Demandeurs d'emploi (catégories A, B, C) en Pays de la Loire",
                     "demandeurs_par_offre_pdl": "Demandeurs d'emploi par offre en Pays de la Loire (plus c'est bas, moins il y a de concurrence)",
                     "offres_12m_france": "Offres sur 12 mois en France métropolitaine",
                     "demandeurs_france": "Demandeurs d'emploi en France métropolitaine",
                     "demandeurs_par_offre_france": "Demandeurs d'emploi par offre en France métropolitaine",
                     "tension_pdl": "Indicateur de tension du marché en Pays de la Loire, de 1 (faible) à 5 (très forte)",
                     "tension_france": "Indicateur de tension en France, de 1 à 5",
                     "couverture_profil_pct": "Part des compétences du métier couvertes par le profil de l'auteur (%)",
                     "competences_a_acquerir": "Compétences du métier non couvertes par le profil de l'auteur, séparées par ' · '"}},
    "competences_metiers": {
        "description": "Projet emploi : compétences (savoirs ROME) de chaque métier data, et leur couverture par le profil de l'auteur.",
        "colonnes": {"code_rome": "Code ROME du métier",
                     "metier": "Nom du métier",
                     "competence": "Libellé de la compétence",
                     "couvert": "'Oui' si la compétence est couverte par le profil de l'auteur, 'Non' sinon",
                     "dans_mon_profil": "Élément du profil de l'auteur qui couvre la compétence (vide si non couverte)"}},
    "indicateurs_emploi": {
        "description": "Projet emploi : chiffres clés, une ligne par indicateur.",
        "colonnes": {"indicateur": "Identifiant court de l'indicateur (ex. 'part_cdi')",
                     "libelle": "Description de l'indicateur en français",
                     "valeur": "Valeur numérique"}},
    "valeur_verte": {
        "description": "Projet valeur verte : écart de prix au m² des logements selon l'étiquette DPE, Pays de la Loire, ventes 2021-2025, modèle à caractéristiques égales.",
        "colonnes": _VV},
    "valeur_verte_departement": {
        "description": "Projet valeur verte : mêmes écarts de prix que valeur_verte, estimés département par département.",
        "colonnes": {**_DEP, **_VV}},
    "communes_dpe": {
        "description": "Projet valeur verte : une ligne par commune des Pays de la Loire, prix et part de passoires thermiques (DPE F ou G).",
        "colonnes": {**_DEP,
                     "code_commune": "Code INSEE de la commune (texte)",
                     "nom_commune": "Nom de la commune",
                     "prix_m2_median": "Prix médian au m² des ventes 2021-2025 en € (vide si moins de 10 ventes)",
                     "n_ventes": "Nombre de ventes de logements 2021-2025",
                     "n_dpe": "Nombre de DPE de logements existants",
                     "part_fg_pct": "Part des DPE classés F ou G (%), vide si moins de 30 DPE",
                     "part_g_pct": "Part des DPE classés G (%), vide si moins de 30 DPE",
                     "affiche": "1 si la commune a au moins 30 DPE (parts publiables), 0 sinon",
                     "lat_commune": "Latitude du centre de la commune",
                     "lon_commune": "Longitude du centre de la commune",
                     "lieu": "Libellé 'Commune, Département, France'"}},
    "departements_dpe": {
        "description": "Projet valeur verte : passoires thermiques et prix par département.",
        "colonnes": {**_DEP,
                     "n_dpe": "Nombre de DPE de logements existants",
                     "part_fg_pct": "Part des DPE classés F ou G (%)",
                     "part_g_pct": "Part des DPE classés G (%)",
                     "n_ventes": "Nombre de ventes de logements 2021-2025",
                     "prix_m2_median": "Prix médian au m² des ventes (€)"}},
    "rapprochement": {
        "description": "Projet valeur verte : résultat du rapprochement des ventes avec leur DPE, par département ; la ligne code_departement = 'Total' donne la région.",
        "colonnes": {**_DEP,
                     "ventes": "Nombre de ventes étudiées",
                     "adresse": "Ventes rapprochées de leur DPE par l'adresse",
                     "proximite": "Ventes rapprochées par proximité géographique (≤ 50 m)",
                     "ambigues": "Ventes écartées car plusieurs DPE possibles",
                     "sans_dpe": "Ventes sans DPE trouvé",
                     "taux_pct": "Taux de rapprochement (%) = (adresse + proximite) / ventes"}},
    "prix_type_bien": {
        "description": "Projet valeur verte : prix médian au m² et surface médiane de TOUTES les ventes de logements (DVF, juillet 2021 - décembre 2025), par département (code_departement 'Total' = Pays de la Loire) et type de bien. Table à utiliser pour « combien coûte une maison / un appartement » dans un département ou la région.",
        "colonnes": {**_DEP,
                     "type_bien": "'Maison' ou 'Appartement'",
                     "prix_m2_median": "Prix médian au m² en € (vide si moins de 100 ventes)",
                     "surface_mediane": "Surface habitable médiane en m²",
                     "n_ventes": "Nombre de ventes",
                     "affiche": "1 si publiable (au moins 100 ventes), 0 sinon"}},
    "prix_annee": {
        "description": "Projet valeur verte : prix médian au m² de toutes les ventes par département (code_departement 'Total' = Pays de la Loire), type de bien et année de vente, de 2021 à 2025. Attention : 2021 ne couvre que juillet à décembre.",
        "colonnes": {**_DEP,
                     "type_bien": "'Maison' ou 'Appartement'",
                     "annee": "Année de vente (2021 à 2025, nombre entier)",
                     "prix_m2_median": "Prix médian au m² en € (vide si moins de 100 ventes)",
                     "n_ventes": "Nombre de ventes",
                     "affiche": "1 si publiable (au moins 100 ventes), 0 sinon"}},
    "prix_etiquette": {
        "description": "Projet valeur verte : prix médian au m² OBSERVÉ des ventes reliées à leur DPE (2021-2025), par département (code_departement 'Total' = Pays de la Loire), type de bien et étiquette. Ce n'est pas un prix à caractéristiques égales : il mélange l'effet de l'étiquette avec ceux du lieu, de l'âge et de la taille du logement.",
        "colonnes": {**_DEP,
                     "type_bien": "'Maison' ou 'Appartement'",
                     "etiquette": "Étiquette DPE de A (meilleure) à G (pire)",
                     "prix_m2_median": "Prix médian au m² observé en € (vide si moins de 100 ventes)",
                     "n": "Nombre de ventes",
                     "affiche": "1 si le prix est publiable (au moins 100 ventes), 0 sinon"}},
    "indicateurs_valeur_verte": {
        "description": "Projet valeur verte : chiffres clés, une ligne par indicateur (ex. 'valeur_verte_maison_G_pct', 'part_fg_region_pct').",
        "colonnes": {"indicateur": "Identifiant de l'indicateur",
                     "valeur": "Valeur numérique"}},
}


def decrire_schema(chemin_db: Path) -> str:
    lignes = []
    with sqlite3.connect(chemin_db) as con:
        for table, desc in DESCRIPTIONS.items():
            cols = [f"  {c[1]} {c[2] or 'TEXT'} -- {desc['colonnes'][c[1]]}"
                    for c in con.execute(f"PRAGMA table_info({table})")]
            bloc = f"-- {desc['description']}\n{table}(\n" + ",\n".join(cols) + "\n)"
            noms = [c[1] for c in con.execute(f"PRAGMA table_info({table})")]
            if "indicateur" in noms:
                champs = "indicateur, libelle" if "libelle" in noms else "indicateur"
                valeurs = [f"  '{r[0]}'" + (f" : {r[1]}" if len(r) > 1 else "")
                           for r in con.execute(f"SELECT {champs} FROM {table} ORDER BY rowid")]
                bloc += "\nValeurs exactes de indicateur :\n" + "\n".join(valeurs)
            lignes.append(bloc)
    return "\n\n".join(lignes)
