import shutil

import pytest

from tridoc.synth import generer

tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract absent")


@pytest.fixture(scope="session")
def demandes():
    return generer(400, graine=11)
