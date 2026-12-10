from streamlit.testing.v1 import AppTest

from tests.faux_client import FauxClient, ok

SQL_OK = "SELECT etiquette, effet_pct FROM valeur_verte WHERE type_bien = 'Maison' AND affiche = 1"


def _app(client=None):
    at = AppTest.from_file("../app.py", default_timeout=30)
    if client is not None:
        at.session_state["client"] = client
    return at.run()


def _demander(at, question):
    at.text_input(key="question").set_value(question)
    at.button(key="demander").click()
    return at.run()


def test_demarre_sans_cle():
    at = _app()
    assert not at.exception
    assert any("indisponible" in w.value for w in at.warning)


def test_suggestion_affiche_tableau():
    at = _app()
    at.button(key="suggestion_0").click()
    at.run()
    assert not at.exception and len(at.dataframe) == 1
    assert any("SELECT" in c.value for c in at.code)


def test_cinq_questions_puis_refus():
    at = _app(FauxClient([ok(SQL_OK)] * 6))
    for _ in range(5):
        at = _demander(at, "Quelle est la valeur verte ?")
        assert not at.exception and len(at.dataframe) == 1
    at = _demander(at, "Encore une ?")
    assert any("limite" in i.value.lower() for i in list(at.info) + list(at.warning))


def test_quota_ne_decompte_pas():
    from google.genai import errors
    e = errors.ClientError(429, {"error": {"code": 429, "message": "q", "status": "RESOURCE_EXHAUSTED"}})
    at = _app(FauxClient([e] * 4 + [ok(SQL_OK)]))  # modèle principal + 3 secours épuisés
    at = _demander(at, "Q1")
    assert at.session_state["questions_posees"] == 0
    at = _demander(at, "Q2")
    assert at.session_state["questions_posees"] == 1


def test_hors_perimetre():
    at = _app(FauxClient([{"statut": "hors_perimetre", "sql": "", "explication": "Je ne réponds que sur les Pays de la Loire."}]))
    at = _demander(at, "Prix à Lyon ?")
    assert any("Pays de la Loire" in i.value for i in at.info) and len(at.dataframe) == 0


def test_indisponible_ne_plante_pas_et_ne_decompte_pas():
    from google.genai import errors
    e = errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})
    at = _app(FauxClient([e] * 6))
    at = _demander(at, "Q1")
    assert not at.exception and at.session_state["questions_posees"] == 0
    assert any("momentanément" in w.value for w in at.warning)


def test_tableau_en_francais():
    at = _app()
    at.button(key="suggestion_4").click()          # évolution des offres data
    at.run()
    assert not at.exception
    colonnes = list(at.dataframe[0].value.columns)
    assert colonnes == ["Trimestre", "Offres data (12 mois)"]


def test_compte_sans_alias_lisible():
    at = _app(FauxClient([ok("SELECT COUNT(*) FROM communes_dpe WHERE code_departement = '72'")]))
    at = _demander(at, "Combien de communes en Sarthe ?")
    assert not at.exception
    assert list(at.dataframe[0].value.columns) == ["Nombre"]


def test_reponse_approchee_signalee():
    rep = {**ok(SQL_OK), "limite": "Je n'ai pas le prix en €/m² par étiquette."}
    at = _demander(_app(FauxClient([rep])), "Combien coûte une maison A au m² ?")
    assert not at.exception
    assert any("Réponse approchée" in w.value and "€/m²" in w.value for w in at.warning)


def test_reponse_exacte_sans_avertissement():
    at = _demander(_app(FauxClient([ok(SQL_OK)])), "Décote par étiquette ?")
    assert not any("Réponse approchée" in w.value for w in at.warning)
