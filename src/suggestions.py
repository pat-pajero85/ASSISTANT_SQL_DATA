"""Questions suggérées : SQL écrit à l'avance, aucune requête à l'IA."""
from pathlib import Path

from src.assistant import Resultat
from src.dictionnaire import DESCRIPTIONS
from src.execution import executer
from src.garde_fous import valider_sql

SUGGESTIONS = [
    {"theme": "valeur_verte",
     "question": "Combien vaut l'étiquette DPE sur le prix d'une maison ?",
     "sql": "SELECT etiquette, effet_pct, ic_bas_pct, ic_haut_pct, n FROM valeur_verte WHERE type_bien = 'Maison' AND affiche = 1 ORDER BY etiquette",
     "explication": "Je lis, pour chaque étiquette, l'écart de prix au m² d'une maison par rapport à une maison classée D, à caractéristiques égales."},
    {"theme": "valeur_verte",
     "question": "Où la décote d'une maison G est-elle la plus forte ?",
     "sql": "SELECT nom_departement, effet_pct FROM valeur_verte_departement WHERE type_bien = 'Maison' AND etiquette = 'G' AND affiche = 1 ORDER BY effet_pct",
     "explication": "Je compare, département par département, la décote d'une maison classée G par rapport à une maison D."},
    {"theme": "valeur_verte",
     "question": "Quel département compte le plus de passoires thermiques ?",
     "sql": "SELECT nom_departement, part_fg_pct, n_dpe FROM departements_dpe ORDER BY part_fg_pct DESC",
     "explication": "Je classe les départements selon la part de leurs DPE classés F ou G."},
    {"theme": "emploi",
     "question": "Quels métiers data recrutent le plus en Pays de la Loire ?",
     "sql": "SELECT metier, offres_12m_pdl, demandeurs_par_offre_pdl FROM metiers_data ORDER BY offres_12m_pdl DESC",
     "explication": "Je classe les métiers data selon leur nombre d'offres sur 12 mois dans la région, avec la concurrence entre candidats."},
    {"theme": "emploi",
     "question": "Comment évoluent les offres data dans la région ?",
     "sql": "SELECT periode, offres_data FROM evolution_offres WHERE territoire = '52' ORDER BY periode",
     "explication": "Je suis, trimestre par trimestre, le nombre d'offres data des 12 derniers mois en Pays de la Loire."},
    {"theme": "emploi",
     "question": "Où se concentrent les offres data dans la région ?",
     "sql": "SELECT nom_departement, offres_data, part_des_offres_data_regionales_pct FROM offres_par_departement ORDER BY offres_data DESC",
     "explication": "Je répartis les offres data de la région entre ses cinq départements."},
]


def repondre_suggestion(index: int, chemin_db: Path) -> Resultat:
    s = SUGGESTIONS[index]
    sql = valider_sql(s["sql"], set(DESCRIPTIONS))
    return Resultat(statut="ok", question=s["question"], sql=sql,
                    explication=s["explication"], donnees=executer(sql, chemin_db))
