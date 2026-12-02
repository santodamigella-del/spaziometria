"""
tests/test_pyramid.py
Test unitari sul motore di Piramidazione numerica e ciclometrica a 90.
"""

import os
import pytest
from core.archive_loader import ArchiveLoader
from engines.pyramid import PyramidEngine, RisultatoPiramide


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_calcolo_piramide_sommativa_manuale():
    base = [10, 20, 30, 40, 50]
    res = PyramidEngine.calcola_piramide(base, modalita="Sommativa 90")

    assert isinstance(res, RisultatoPiramide)
    assert len(res.livelli) == 5
    assert res.livelli[0].numeri == [10, 20, 30, 40, 50]
    assert res.livelli[1].numeri == [30, 50, 70, 90]
    assert res.livelli[2].numeri == [80, 30, 70]
    assert res.livelli[3].numeri == [20, 10]
    assert res.livelli[4].numeri == [30]
    assert res.vertice == 30

    # Pronostici
    assert res.ambata_consigliata == 30
    assert 1 <= res.ambo_consigliato[0] <= 90
    assert 1 <= res.ambo_consigliato[1] <= 90
    assert len(res.terzina_consigliata) == 3


def test_calcolo_piramide_distanza_ciclometrica():
    base = [10, 30, 75]
    # Livello 1: dist(10,30)=20, dist(30,75)=45
    # Livello 2: dist(20,45)=25
    res = PyramidEngine.calcola_piramide(base, modalita="Distanza Ciclometrica")
    assert len(res.livelli) == 3
    assert res.livelli[1].numeri == [20, 45]
    assert res.vertice == 25


def test_calcolo_piramide_da_estrazione_archivio(archivio):
    engine = PyramidEngine(archivio)
    res = engine.piramide_da_estrazione(
        ruota="BA",
        id_concorso_o_idx=len(archivio) // 2,
        modalita="Sommativa 90",
        colpi_verifica=9
    )

    assert res.ruota_riferimento == "BA"
    assert 1 <= res.vertice <= 90
    assert res.esito_verifica is not None
    assert isinstance(res.esito_verifica.positivo, bool)
