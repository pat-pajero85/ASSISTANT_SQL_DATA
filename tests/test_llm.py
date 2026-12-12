import pytest
from google.genai import errors

from src.exemples import EXEMPLES
from src.llm import QuotaEpuise, ReponseInvalide, construire_prompt, demander
from tests.faux_client import FauxClient, ok


def test_reponse_valide():
    c = FauxClient([ok("SELECT 1", "Un test.")])
    r = demander("prompt", c, "m")
    assert (r.statut, r.sql, r.explication) == ("ok", "SELECT 1", "Un test.")
    assert (r.tokens_entree, r.tokens_sortie) == (100, 20) and r.duree_ms >= 0


def test_bloc_json_markdown():
    c = FauxClient(['```json\n{"statut": "hors_perimetre", "sql": "", "explication": "Hors sujet."}\n```'])
    assert demander("p", c, "m").statut == "hors_perimetre"


@pytest.mark.parametrize("brut", ['{"statut": "ok"}', '{"statut": "peut-etre", "sql": "", "explication": ""}', "pas du json"])
def test_reponse_invalide(brut):
    with pytest.raises(ReponseInvalide):
        demander("p", FauxClient([brut]), "m")


def test_quota():
    e = errors.ClientError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
    with pytest.raises(QuotaEpuise):
        demander("p", FauxClient([e]), "m")


def test_prompt():
    avec = construire_prompt("Ma question ?", "SCHEMA_X", "GLOSSAIRE_Y")
    sans = construire_prompt("Ma question ?", "SCHEMA_X", "GLOSSAIRE_Y", avec_exemples=False)
    for p in (avec, sans):
        assert "SCHEMA_X" in p and "GLOSSAIRE_Y" in p and "Ma question ?" in p and "hors_perimetre" in p
    assert EXEMPLES[0]["sql"] in avec and EXEMPLES[0]["sql"] not in sans
    err = construire_prompt("Q", "S", "G", erreur_precedente="SELECT x -> no such column: x")
    assert "no such column: x" in err


def test_exemples():
    assert 6 <= len(EXEMPLES) <= 8
    assert all({"question", "sql", "explication"} <= set(e) for e in EXEMPLES)


def test_exemples_executables():
    from src import config
    from src.dictionnaire import DESCRIPTIONS
    from src.execution import executer
    from src.garde_fous import valider_sql
    for e in EXEMPLES:
        assert len(executer(valider_sql(e["sql"], set(DESCRIPTIONS)), config.BASE)) > 0, e["question"]


def _serveur():
    return errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})


def test_service_indisponible():
    from src.llm import ServiceIndisponible
    with pytest.raises(ServiceIndisponible):
        demander("p", FauxClient([_serveur()]), "m")


def test_reflexion_reduite_puis_repli():
    c = FauxClient([ok("SELECT 1")])
    demander("p", c, "m")
    assert c.configs[0].thinking_config.thinking_level.name == "LOW"
    refus = errors.ClientError(400, {"error": {"code": 400, "message": "thinking_level is not supported", "status": "INVALID_ARGUMENT"}})
    c = FauxClient([refus, ok("SELECT 1")])
    assert demander("p", c, "m").sql == "SELECT 1"
    assert c.configs[1].thinking_config is None


def test_prompt_privilegie_indicateurs():
    assert "indicateurs_emploi" in construire_prompt("Q", "S", "G")


def test_limite_lue_et_facultative():
    r = demander("p", FauxClient([{**ok("SELECT 1"), "limite": "Je n'ai pas le prix par étiquette."}]), "m")
    assert r.limite == "Je n'ai pas le prix par étiquette."
    assert demander("p", FauxClient([ok("SELECT 1")]), "m").limite == ""   # champ absent : vide


def test_prompt_demande_de_signaler_les_approximations():
    from src.llm import SCHEMA_REPONSE
    p = construire_prompt("Q", "S", "G")
    assert '"limite"' in p and "limite" in SCHEMA_REPONSE["properties"]
    assert any(e.get("limite") for e in EXEMPLES)                  # un exemple de réponse approchée
    assert sum(1 for e in EXEMPLES if e.get("limite")) == 1



def test_prompt_prix_observe():
    p = construire_prompt("Q", "S", "G")
    assert "prix_etiquette" in p and "observé" in p



def test_prompt_oriente_vers_les_tables_de_prix():
    p = construire_prompt("Q", "S", "G")
    assert "prix_type_bien" in p and "prix_annee" in p


def test_prompt_regles_de_routage_et_prudence():
    p = construire_prompt("Q", "S", "G")
    assert "sans type de bien précisé → departements_dpe" in p
    assert "N'utilise \"hors_perimetre\" que si aucune table ne contient de donnée proche" in p
