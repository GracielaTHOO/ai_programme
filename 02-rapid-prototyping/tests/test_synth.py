import json
from collections import Counter
from datetime import date

from tridoc.referentiel import CANAUX, MOTIFS, TYPES_PIECES, pieces_manquantes
from tridoc.synth import DELAI_URGENCE_HOSPI_J, generer, montant


def test_deterministe():
    a = [d.annotation() for d in generer(30, graine=3)]
    b = [d.annotation() for d in generer(30, graine=3)]
    c = [d.annotation() for d in generer(30, graine=4)]
    assert json.dumps(a) == json.dumps(b)
    assert json.dumps(a) != json.dumps(c)


def test_identifiants(demandes):
    assert demandes[0].id == "D0001"
    assert generer(2, graine=1, prefixe="T", debut=5)[1].id == "T0006"
    ids = [p.id for d in demandes for p in d.pieces]
    assert len(ids) == len(set(ids))


def test_vocabulaire(demandes):
    assert {d.motif for d in demandes} == set(MOTIFS)
    assert {d.canal for d in demandes} == set(CANAUX)
    assert {p.type for d in demandes for p in d.pieces} == set(TYPES_PIECES)


def test_repartition_plausible(demandes):
    motifs = Counter(d.motif for d in demandes)
    assert 0.20 < motifs["question_remboursement"] / len(demandes) < 0.36
    part_reclamations = sum(d.reclamation for d in demandes) / len(demandes)
    assert 0.12 < part_reclamations < 0.25  # 10 % de motif + insatisfaction exprimée ailleurs


def test_reclamation_et_motif(demandes):
    assert all(d.reclamation for d in demandes if d.motif == "reclamation")
    secondaires = [d for d in demandes if d.reclamation and d.motif != "reclamation"]
    assert secondaires, "il faut des réclamations dans d'autres motifs"


def test_scans(demandes):
    for d in demandes:
        if d.canal == "courrier":
            assert d.degradation_courrier in {"leger", "moyen", "fort"}
            assert all(p.degradation for p in d.pieces)
        else:
            assert d.degradation_courrier == ""


def test_pieces_manquantes_coherentes(demandes):
    for d in demandes:
        assert d.pieces_manquantes == pieces_manquantes(d.motif, [p.type for p in d.pieces])
    assert any(d.pieces_manquantes for d in demandes)


def test_montants_des_devis(demandes):
    devis = [p for d in demandes for p in d.pieces if p.type.startswith("devis")]
    assert devis
    for p in devis:
        total, secu, rac = (
            float(p.champs[k]) for k in ("montant_total", "part_secu", "reste_a_charge")
        )
        assert round(total - secu, 2) == rac
        assert any(montant(total) in ligne for ligne in p.lignes)


def test_montant_format_francais():
    assert montant(1234.5) == "1 234,50 €"
    assert montant(9.09) == "9,09 €"


def test_iban_valide(demandes):
    ribs = [p for d in demandes for p in d.pieces if p.type == "rib"]
    for p in ribs:
        iban = p.champs["iban"].replace(" ", "")
        assert iban.startswith("FR") and len(iban) == 27 and iban[4:9] == "99999"
        chiffres = "".join(str(int(c, 36)) for c in iban[4:] + iban[:4])
        assert int(chiffres) % 97 == 1


def test_urgence_hospitalisation_proche(demandes):
    for d in demandes:
        for p in d.pieces:
            if p.type == "compte_rendu":
                ligne = next(x for x in p.lignes if x.startswith("Hospitalisation"))
                jj, mm, aaaa = ligne.rsplit(" ", 1)[1].rstrip(".").split("/")
                ecart = date(int(aaaa), int(mm), int(jj)) - date.fromisoformat(d.date_reception)
                if ecart.days < DELAI_URGENCE_HOSPI_J:
                    assert d.urgence


def test_annotation_sans_texte_des_pieces(demandes):
    ann = demandes[0].annotation()
    assert "texte" in ann and all("lignes" not in p for p in ann["pieces"])
