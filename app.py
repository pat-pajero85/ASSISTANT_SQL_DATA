"""Assistant SQL : interrogez mes données en français."""
import os

import altair as alt
import streamlit as st

from src import config
from src.affichage import LOCALE_FR, libelle, tableau
from src.assistant import Resultat, repondre
from src.dictionnaire import DESCRIPTIONS
from src.glossaire import GLOSSAIRE
from src.graphique import choisir_graphique
from src.suggestions import SUGGESTIONS, repondre_suggestion

st.set_page_config(page_title="Assistant SQL — Patrick MWANIA MAZEMBE", page_icon="🔎", layout="wide")

st.markdown("""
<style>
.bandeau {background:#1E293B; color:#fff; padding:18px 24px 14px; border-radius:8px; margin-bottom:6px;}
.bandeau h1 {color:#fff; font-size:1.7rem; margin:0;}
.bandeau p {color:#CBD5E1; margin:4px 0 0;}
.dpe {display:flex; height:5px; margin-bottom:18px;}
.dpe span {flex:1;}
.pied {color:#64748B; font-size:0.8rem; margin-top:24px;}
</style>
<div class="bandeau"><h1>Interrogez mes données en français</h1>
<p>Emploi data et valeur verte des logements en Pays de la Loire · l'IA écrit la requête SQL, la base répond.</p></div>
<div class="dpe"><span style="background:#009C6D"></span><span style="background:#52B153"></span><span style="background:#A5CC74"></span><span style="background:#F4E70F"></span><span style="background:#F0B40F"></span><span style="background:#EB8235"></span><span style="background:#D7221F"></span></div>
""", unsafe_allow_html=True)


def _cle_api() -> str | None:
    try:
        cle = st.secrets.get(config.NOM_SECRET_CLE) or st.secrets.get("GEMINI_API_KEY")
    except Exception:
        cle = None
    return cle or os.environ.get("GEMINI_API_KEY")


def _client():
    if "client" not in st.session_state:
        cle = _cle_api()
        if cle:
            from src.llm import creer_client
            st.session_state["client"] = creer_client(cle)
        else:
            st.session_state["client"] = None
    return st.session_state["client"]


st.session_state.setdefault("questions_posees", 0)
st.session_state.setdefault("resultat", None)
client = _client()
modele = st.session_state.get("modele", config.MODELE_DEFAUT)

# ---- Questions suggérées
st.markdown("**Questions suggérées** · réponse immédiate")
colonnes = st.columns(3)
for i, s in enumerate(SUGGESTIONS):
    if colonnes[i % 3].button(s["question"], key=f"suggestion_{i}", width="stretch"):
        st.session_state["resultat"] = repondre_suggestion(i, config.BASE)

# ---- Question libre
restantes = config.QUESTIONS_PAR_SESSION - st.session_state["questions_posees"]
st.markdown("**Votre question**")
c1, c2 = st.columns([5, 1])
question = c1.text_input("Votre question", key="question", label_visibility="collapsed",
                         placeholder="Ex. : Quelle est la décote d'un appartement classé F ?",
                         disabled=client is None)
demander = c2.button("Demander", key="demander", type="primary", width="stretch",
                     disabled=client is None)
if client is None:
    st.warning("Questions libres indisponibles pour le moment (IA non configurée). Les questions suggérées fonctionnent.")
elif demander and question.strip():
    if restantes <= 0:
        st.info(f"Vous avez atteint la limite de {config.QUESTIONS_PAR_SESSION} questions libres pour cette visite. Les questions suggérées restent disponibles.")
    else:
        with st.spinner("L'IA écrit la requête…"):
            res = repondre(question.strip(), client, modele, config.BASE)
        if res.statut not in ("quota", "indisponible"):
            st.session_state["questions_posees"] += 1
        st.session_state["resultat"] = res
st.caption(f"Questions libres restantes : {max(0, config.QUESTIONS_PAR_SESSION - st.session_state['questions_posees'])}/{config.QUESTIONS_PAR_SESSION}")


def _graphique(df, choix):
    # Champs passés explicitement (field=…) : un nom comme COUNT(*) n'est pas réinterprété par Altair.
    x = alt.X(field=choix["x"], type="nominal", sort=None, title=None)
    y = alt.Y(field=choix["y"], type="quantitative", title=libelle(choix["y"]), axis=alt.Axis(format=",~r", tickCount=8))
    infobulle = [alt.Tooltip(field=choix["x"], type="nominal", title=libelle(choix["x"])),
                 alt.Tooltip(field=choix["y"], type="quantitative", title=libelle(choix["y"]), format=",~r")]
    if choix["type"] == "courbe":
        g = alt.Chart(df).mark_line(point=True, color="#1E293B").encode(x=x, y=y, tooltip=infobulle)
    elif choix.get("horizontal"):
        # Libellés longs : catégories à gauche, écrites en entier ; hauteur selon le nombre de barres.
        # Hauteur par barre (alt.Step) : chaque libellé a sa place, quel que soit le nombre de barres.
        g = alt.Chart(df, height=alt.Step(34)).mark_bar().encode(
            y=alt.Y(field=choix["x"], type="nominal", sort=None, title=None,
                    axis=alt.Axis(labelLimit=320, labelOverlap=False)),
            x=alt.X(field=choix["y"], type="quantitative", title=libelle(choix["y"]),
                    axis=alt.Axis(format=",~r", tickCount=8)),
            tooltip=infobulle,
            color=alt.condition(alt.datum[choix["y"]] < 0, alt.value("#D7221F"), alt.value("#009C6D")))
    else:
        g = alt.Chart(df).mark_bar().encode(
            x=x, y=y, tooltip=infobulle,
            color=alt.condition(alt.datum[choix["y"]] < 0, alt.value("#D7221F"), alt.value("#009C6D")))
    st.altair_chart(g.configure(locale=LOCALE_FR), width="stretch")


def _afficher(res: Resultat):
    st.markdown(f"#### {res.question}")
    if res.statut in ("ok", "vide"):
        if res.limite:
            st.warning(f"**Réponse approchée.** {res.limite}")
        if res.explication:
            st.success(res.explication)
        if res.statut == "vide":
            st.info(res.message)
        else:
            choix = choisir_graphique(res.donnees)
            if choix:
                g, t = st.columns([3, 2])
                with g:
                    _graphique(res.donnees, choix)
                t.dataframe(tableau(res.donnees), hide_index=True, width="stretch")
            else:
                st.dataframe(tableau(res.donnees), hide_index=True, width="stretch")
    elif res.statut == "hors_perimetre":
        st.info(res.explication or "Cette question sort du périmètre de mes données.")
    elif res.statut == "refusee":
        st.error(res.message)
    else:
        st.warning(res.message)
    if res.sql:
        with st.expander("Requête SQL", expanded=True):
            st.code(res.sql, language="sql")
    if res.tokens:
        st.caption(f"Réponse en {res.duree_ms / 1000:.1f} s · {res.tokens} tokens · {res.modele}")


if st.session_state["resultat"] is not None:
    st.divider()
    _afficher(st.session_state["resultat"])

st.divider()
with st.expander("Ce que je sais répondre"):
    st.markdown("**Définitions**")
    for g in GLOSSAIRE:
        st.markdown(f"- **{g['terme']}** : {g['definition']}")
    st.markdown("**Tables disponibles**")
    for t, d in DESCRIPTIONS.items():
        st.markdown(f"- `{t}` : {d['description']}")
with st.expander("Comment ça marche"):
    st.markdown("""
Pour une personne qui ne sait pas écrire de SQL : une question en français, une réponse chiffrée vérifiable, sans attendre l'équipe data.

1. **Question** en français.
2. **IA (Gemini)** : elle reçoit la description des tables et le glossaire, et propose une requête SQL avec une explication.
3. **Contrôle** : la requête est vérifiée avant d'être lancée (lecture seule, une seule instruction, tables connues, 200 lignes et 3 secondes au maximum). Une question hors sujet est signalée au lieu d'être inventée.
4. **Base** : la requête s'exécute sur une copie en lecture seule des résultats agrégés de mes projets.
5. **Réponse** : explication, tableau, graphique et requête SQL, toujours visible pour être vérifiée.
""")
st.markdown(f"""<div class="pied">Données : France Travail (marché du travail), DGFiP/Etalab (DVF), ADEME (DPE) — résultats agrégés uniquement.
· Code : <a href="{config.URL_GITHUB}">{config.URL_GITHUB}</a> · Patrick MWANIA MAZEMBE, data analyst</div>""",
            unsafe_allow_html=True)
