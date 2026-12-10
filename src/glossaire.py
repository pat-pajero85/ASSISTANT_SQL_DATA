"""Glossaire métier : une seule définition par indicateur, pour l'IA comme pour les humains."""

GLOSSAIRE = [
    {"terme": "Valeur verte (prime ou décote)",
     "definition": "Écart de prix au m² d'un logement selon son étiquette DPE, par rapport à un logement classé D, à surface, commune, époque de construction et trimestre de vente égaux. Positif = prime, négatif = décote.",
     "tables": ["valeur_verte", "valeur_verte_departement"]},
    {"terme": "Prix observé par étiquette",
     "definition": "Prix médian au m² des ventes d'une étiquette donnée, tel qu'il a été payé. Il ne compare pas des logements identiques : les logements G sont plus souvent anciens et ruraux. Pour l'effet propre de l'étiquette, utiliser la valeur verte.",
     "tables": ["prix_etiquette"]},
    {"terme": "Passoire thermique",
     "definition": "Logement dont le DPE est classé F ou G.",
     "tables": ["communes_dpe", "departements_dpe"]},
    {"terme": "Résultat publiable",
     "definition": "Un écart de prix n'est publié qu'à partir de 100 ventes ; une part de passoires communale qu'à partir de 30 DPE ; un prix médian communal qu'à partir de 10 ventes.",
     "tables": ["valeur_verte", "valeur_verte_departement", "communes_dpe"]},
    {"terme": "Taux de rapprochement",
     "definition": "Part des ventes reliées à leur DPE, par l'adresse ou par proximité géographique.",
     "tables": ["rapprochement"]},
    {"terme": "Offres data",
     "definition": "Offres d'emploi des 9 métiers data de la nomenclature ROME (data analyst, data engineer, data scientist, BI…), cumulées sur 12 mois.",
     "tables": ["offres_par_departement", "evolution_offres", "metiers_data"]},
    {"terme": "Concurrence (demandeurs par offre)",
     "definition": "Nombre de demandeurs d'emploi pour une offre : plus il est bas, moins il y a de concurrence pour les candidats.",
     "tables": ["metiers_data"]},
    {"terme": "Tension du marché",
     "definition": "Indicateur France Travail de 1 (faible) à 5 (très forte) : plus il est élevé, plus les employeurs ont du mal à recruter.",
     "tables": ["metiers_data"]},
    {"terme": "Région",
     "definition": "Pays de la Loire : Loire-Atlantique (44), Maine-et-Loire (49), Mayenne (53), Sarthe (72), Vendée (85).",
     "tables": ["offres_par_departement", "departements_dpe", "rapprochement"]},
]


def glossaire_texte() -> str:
    return "\n".join(f"- {g['terme']} : {g['definition']}" for g in GLOSSAIRE)
