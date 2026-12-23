import shutil

import pytest

from tridoc.synth import generer

tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract absent")


@pytest.fixture(scope="session")
def demandes():
    return generer(400, graine=11)


@pytest.fixture(scope="session")
def classeur():
    from tridoc.classement import Classeur

    return Classeur(generer(400, graine=5, prefixe="T"))
