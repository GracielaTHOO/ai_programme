"""Interface de validation des demandes (Streamlit) : ``streamlit run app.py``.

Le gestionnaire voit la file des demandes, triée par priorité (réclamations, urgences, à
vérifier), la proposition de l'IA avec la source de chaque valeur, et les documents. Il valide
ou corrige en un clic ; rien n'est envoyé à l'adhérent.

Variables d'environnement :
- ``TRIDOC_DONNEES`` : dossier des demandes (défaut ``data/test``) ;
- ``TRIDOC_N_DEMANDES`` : nombre de demandes chargées (défaut 60, l'OCR est mis en cache) ;
- ``TRIDOC_N_ENTRAINEMENT`` : taille du jeu d'entraînement (défaut 1 200).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pypdfium2 as pdfium
import streamlit as st

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "src"))

from tridoc.classement import ILLISIBLE, Classeur, Decision  # noqa: E402
from tridoc.jeu import demandes_du_jeu  # noqa: E402
from tridoc.referentiel import MOTIFS, TYPES_PIECES  # noqa: E402
from tridoc.traitement import (  # noqa: E402
    Proposition,
    enregistrer_decision,
    journaliser,
    lire_decision,
    traiter,
)

DONNEES = Path(os.environ.get("TRIDOC_DONNEES", RACINE / "data" / "test"))
N_DEMANDES = int(os.environ.get("TRIDOC_N_DEMANDES", "60"))
N_ENTRAINEMENT = int(os.environ.get("TRIDOC_N_ENTRAINEMENT", "1200"))
JOURNAL = DONNEES / "journal_acces.jsonl"
PRIORITES = {0: "Réclamation", 1: "Urgent", 2: "À vérifier", 3: "Standard"}
LIBELLES_DEVIS = {
    "montant_total": "Montant total (€)",
    "part_secu": "Part Sécurité sociale (€)",
    "reste_a_charge": "Reste à charge (€)",
    "professionnel": "Professionnel",
    "date": "Date du devis",
}


@st.cache_resource(show_spinner="Entraînement des modèles…")
def charger_classeur(n: int) -> Classeur:
    return Classeur(demandes_du_jeu("entrainement", n))


def lister_demandes(dossier: Path, n: int) -> list[str]:
    return sorted(p.parent.name for p in dossier.glob("*/meta.json"))[:n]


@st.cache_resource(show_spinner="Lecture des demandes (OCR) et propositions…")
def preparer(ids: tuple[str, ...], _classeur: Classeur) -> dict[str, Proposition]:
    return {i: traiter(DONNEES / i, _classeur) for i in ids}


def source(d: Decision) -> None:
    """Affiche la source d'une valeur proposée, sous le champ."""
    if d.source is None:
        return
    s = d.source
    extrait = f" · « {s.extrait} »" if s.extrait else ""
    st.caption(f"Source : {s.fichier}, page {s.page}{extrait}")


def formulaire(p: Proposition, utilisateur: str) -> None:
    q = p.qualification
    with st.form(f"decision-{p.lue.id}"):
        motifs = sorted(MOTIFS)
        motif = st.selectbox(
            "Motif",
            motifs,
            index=motifs.index(str(q.motif.valeur)),
            format_func=lambda m: MOTIFS[m],
        )
        source(q.motif)
        col1, col2 = st.columns(2)
        with col1:
            recl = st.toggle("Réclamation", value=bool(q.reclamation.valeur))
            source(q.reclamation)
        with col2:
            urg = st.toggle("Urgent", value=bool(q.urgence.valeur))
            source(q.urgence)

        finales: dict[str, object] = {"motif": motif, "reclamation": recl, "urgence": urg}
        if q.types_pieces:
            st.markdown("**Pièces jointes**")
        types = [*sorted(TYPES_PIECES), ILLISIBLE]
        for t in q.types_pieces:
            if t.source is None:
                continue
            fichier = t.source.fichier
            finales[f"type:{fichier}"] = st.selectbox(
                fichier,
                types,
                index=types.index(str(t.valeur)),
                format_func=lambda x: TYPES_PIECES.get(x, "Illisible, à vérifier"),
            )
            source(t)

        for d in p.devis:
            st.markdown(f"**Devis {d.fichier}**")
            for nom, champ in d.champs.items():
                finales[f"devis:{d.fichier}:{nom}"] = (
                    st.text_input(LIBELLES_DEVIS[nom], value=champ.valeur or "") or None
                )
                if champ.source is not None:
                    st.caption(f"Source : page {champ.source.page} · « {champ.source.extrait} »")

        valide = st.form_submit_button("Valider", type="primary")
    if valide:
        if not utilisateur:
            st.error("Indiquez votre identifiant de gestionnaire avant de valider.")
            return
        corriges = enregistrer_decision(DONNEES / p.lue.id, p, finales, utilisateur, JOURNAL)
        if corriges:
            message = f"{p.lue.id} : {len(corriges)} correction(s) : " + ", ".join(corriges)
        else:
            message = f"{p.lue.id} : proposition validée sans correction."
        # Message conservé le temps de recharger la page : la demande quitte alors la file.
        st.session_state["confirmation"] = message
        st.rerun()


def documents(p: Proposition) -> None:
    lue = p.lue
    docs = [lue.message, *lue.pieces]
    onglets = st.tabs([d.fichier for d in docs])
    for onglet, doc in zip(onglets, docs, strict=True):
        with onglet:
            for page in doc.pages:
                conf = f" · confiance OCR {page.confiance:.0f}" if page.methode == "ocr" else ""
                st.caption(f"Page {page.numero} · {page.methode}{conf}")
                st.text(page.texte or "(aucun texte lu)")
            chemin = DONNEES / lue.id / doc.fichier
            if chemin.suffix == ".pdf" and st.checkbox("Voir le document", key=f"v-{chemin}"):
                pdf = pdfium.PdfDocument(chemin)
                try:
                    for page in pdf:
                        st.image(page.render(scale=1.2).to_pil(), width="stretch")
                finally:
                    pdf.close()


def main() -> None:
    st.set_page_config(page_title="Tri des demandes · Mutuelle Alizé (fictive)", layout="wide")
    st.title("Tri des demandes écrites")
    st.info(
        "Proposition de l'IA à valider. Rien n'est envoyé à l'adhérent. "
        "Données entièrement fictives."
    )

    if "confirmation" in st.session_state:
        st.success(st.session_state.pop("confirmation"))

    if not DONNEES.exists():
        st.error(f"Dossier {DONNEES} introuvable : lancez `python -m tridoc generer`.")
        return
    ids = lister_demandes(DONNEES, N_DEMANDES)
    if not ids:
        st.error(f"Aucune demande dans {DONNEES} : lancez `python -m tridoc generer`.")
        return

    classeur = charger_classeur(N_ENTRAINEMENT)
    propositions = preparer(tuple(ids), classeur)

    with st.sidebar:
        utilisateur = st.text_input("Gestionnaire", placeholder="identifiant")
        afficher_traitees = st.checkbox("Afficher les demandes déjà traitées")
        file = sorted(propositions.values(), key=lambda p: (p.priorite, p.lue.id))
        if not afficher_traitees:
            file = [p for p in file if lire_decision(DONNEES / p.lue.id) is None]
        st.metric("À traiter", len(file))
        if not file:
            st.success("File vide.")
            return
        choix = st.radio(
            "File",
            [p.lue.id for p in file],
            format_func=lambda i: f"{i} · {PRIORITES[propositions[i].priorite]}",
        )

    p = propositions[choix]
    consultees = st.session_state.setdefault("consultees", set())
    if utilisateur and (utilisateur, p.lue.id) not in consultees:  # une ligne par consultation
        journaliser(JOURNAL, utilisateur, p.lue.id, "consultation")
        consultees.add((utilisateur, p.lue.id))
    st.subheader(f"{p.lue.id} · {p.lue.canal} · reçue le {p.lue.date_reception}")
    st.caption(f"Objet : {p.lue.objet or '(non renseigné)'} · préparée en {p.duree_s:.1f} s")
    for raison in p.a_verifier:
        st.warning(raison)
    if p.pieces.manquantes:
        st.warning("Pièces manquantes : " + ", ".join(p.pieces.manquantes))

    gauche, droite = st.columns([2, 3])
    with gauche:
        formulaire(p, utilisateur)
    with droite:
        documents(p)


main()
