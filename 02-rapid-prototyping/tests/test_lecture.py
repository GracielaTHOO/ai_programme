import json

from tridoc.documents import ecrire_demande
from tridoc.lecture import CACHE, lire_demande
from tridoc.synth import generer


def test_lecture_et_cache(tmp_path):
    d = next(
        x
        for x in generer(80, graine=2)
        if x.canal != "courrier" and x.pieces and not any(p.degradation for p in x.pieces)
    )
    ecrire_demande(d, tmp_path, graine=1)
    lue = lire_demande(tmp_path / d.id)
    assert lue.id == d.id and lue.objet == d.objet and lue.message.texte == d.texte
    assert len(lue.pieces) == len(d.pieces)
    assert lue.duree_lecture_s >= 0
    cache = json.loads((tmp_path / d.id / CACHE).read_text(encoding="utf-8"))
    assert set(cache) == {"message.txt", *(f"{p.id}.pdf" for p in d.pieces)}
    # Second passage : lu depuis le cache, même résultat.
    assert lire_demande(tmp_path / d.id) == lue
    assert lire_demande(tmp_path / d.id, cache=False).message == lue.message


def test_courrier_sans_objet_dans_meta(tmp_path):
    d = next(x for x in generer(80, graine=2) if x.canal == "courrier")
    ecrire_demande(d, tmp_path, graine=1)
    meta = json.loads((tmp_path / d.id / "meta.json").read_text(encoding="utf-8"))
    assert meta["objet"] == "" and meta["message"] == "courrier.pdf"


def test_reecrire_une_demande_invalide_le_cache(tmp_path):
    d = next(x for x in generer(80, graine=2) if x.canal != "courrier")
    ecrire_demande(d, tmp_path, graine=1)
    lire_demande(tmp_path / d.id)
    assert (tmp_path / d.id / CACHE).exists()
    ecrire_demande(d, tmp_path, graine=1)
    assert not (tmp_path / d.id / CACHE).exists()
