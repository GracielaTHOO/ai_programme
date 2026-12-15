import pandas as pd
import pytest

from discovery.synth import generer_demandes


@pytest.fixture(scope="session")
def demandes() -> pd.DataFrame:
    return generer_demandes(n=3_000, graine=7)
