from google.genai import errors

from src import config
from src.assistant import repondre
from tests.faux_client import FauxClient, ok

Q = "Quelle est la décote d'une maison G ?"


def _rep(reponses):
    c = FauxClient(reponses)
    return repondre(Q, c, "m", config.BASE), c


def test_ok():
    r, c = _rep([ok("SELECT etiquette, effet_pct FROM valeur_verte WHERE type_bien='Maison' AND etiquette='G'")])
    assert r.statut == "ok" and r.donnees.iloc[0]["effet_pct"] == -19.5
    assert "LIMIT 200" in r.sql and r.tokens == 120 and len(c.prompts) == 1


def test_correction_apres_erreur():
    r, c = _rep([ok("SELECT colonne_inexistante FROM valeur_verte"),
                 ok("SELECT etiquette FROM valeur_verte")])
    assert r.statut == "ok" and len(c.prompts) == 2
    assert "colonne_inexistante" in c.prompts[1] and r.tokens == 240


def test_deux_echecs():
    r, _ = _rep([ok("SELECT x FROM valeur_verte"), ok("SELECT y FROM valeur_verte")])
    assert r.statut == "erreur" and r.message


def test_refusee_sans_execution():
    r, c = _rep([ok("DELETE FROM valeur_verte")])
    assert r.statut == "refusee" and r.donnees is None and len(c.prompts) == 1


def test_hors_perimetre():
    r, _ = _rep([{"statut": "hors_perimetre", "sql": "", "explication": "Je ne connais que les Pays de la Loire."}])
    assert r.statut == "hors_perimetre" and r.donnees is None and "Pays de la Loire" in r.explication


def test_quota(monkeypatch):
    monkeypatch.setattr(config, "MODELES_SECOURS", [])
    e = errors.ClientError(429, {"error": {"code": 429, "message": "q", "status": "RESOURCE_EXHAUSTED"}})
    r, _ = _rep([e])
    assert r.statut == "quota" and r.message


def test_vide():
    r, _ = _rep([ok("SELECT * FROM valeur_verte WHERE etiquette = 'Z'")])
    assert r.statut == "vide" and r.message


def test_reponse_illisible():
    r, _ = _rep(["n'importe quoi"])
    assert r.statut == "erreur"


def test_delai(monkeypatch):
    monkeypatch.setattr(config, "DELAI_S", 0.1)
    r, _ = _rep([ok("SELECT COUNT(*) FROM communes_dpe a JOIN communes_dpe b JOIN communes_dpe c")] * 2)
    assert r.statut == "erreur" and "s" in r.message


def _serveur():
    return errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})


def test_modele_de_secours(monkeypatch):
    monkeypatch.setattr(config, "MODELES_SECOURS", ["secours"])
    c = FauxClient([_serveur(), ok("SELECT etiquette FROM valeur_verte")])
    r = repondre(Q, c, "principal", config.BASE)
    assert r.statut == "ok" and c.modeles == ["principal", "secours"]


def test_tous_indisponibles(monkeypatch):
    monkeypatch.setattr(config, "MODELES_SECOURS", ["secours"])
    r = repondre(Q, FauxClient([_serveur(), _serveur()]), "principal", config.BASE)
    assert r.statut == "indisponible" and r.message


def test_modele_utilise_renseigne(monkeypatch):
    monkeypatch.setattr(config, "MODELES_SECOURS", ["secours"])
    r = repondre(Q, FauxClient([_serveur(), ok("SELECT etiquette FROM valeur_verte")]), "principal", config.BASE)
    assert r.modele == "secours"


def test_quota_bascule_sur_secours(monkeypatch):
    monkeypatch.setattr(config, "MODELES_SECOURS", ["secours"])
    q = errors.ClientError(429, {"error": {"code": 429, "message": "q", "status": "RESOURCE_EXHAUSTED"}})
    r = repondre(Q, FauxClient([q, ok("SELECT etiquette FROM valeur_verte")]), "principal", config.BASE)
    assert r.statut == "ok" and r.modele == "secours"


def test_limite_transmise():
    rep = {**ok("SELECT etiquette, effet_pct FROM valeur_verte WHERE type_bien='Maison' AND etiquette='A'"),
           "limite": "Je n'ai pas le prix en €/m² par étiquette ; voici l'écart par rapport à une maison D."}
    r, _ = _rep([rep])
    assert r.statut == "ok" and r.limite.startswith("Je n'ai pas le prix")
