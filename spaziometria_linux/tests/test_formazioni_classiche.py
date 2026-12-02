"""
tests/test_formazioni_classiche.py
Test unitari sul motore delle Formazioni Classiche e Tradizionali del Lotto.
"""

import os
import pytest
from core.archive_loader import ArchiveLoader
from engines.formazioni_classiche import (
    FormazioniClassicheEngine, genera_dizionario_formazioni, StatisticaFormazione
)


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_dizionario_formazioni_completezza():
    diz = genera_dizionario_formazioni()
    assert "Figure (9 da 10 numeri)" in diz
    assert len(diz["Figure (9 da 10 numeri)"]) == 9

    assert "Cadenze (10 da 9 numeri)" in diz
    assert len(diz["Cadenze (10 da 9 numeri)"]) == 10

    assert "Decine Naturali (9 da 10 numeri)" in diz
    assert len(diz["Decine Naturali (9 da 10 numeri)"]) == 9

    assert "Radicali (8 quartine)" in diz
    assert len(diz["Radicali (8 quartine)"]) == 8

    assert "Gemelli (1 ottina)" in diz
    assert "Coppie Vertibili (45 coppie)" in diz
    assert len(diz["Coppie Vertibili (45 coppie)"]) == 45
    assert "Coppie Diametrali (dist. 45)" in diz
    assert "Diametrali in Decina (dist. 5)" in diz
    assert "Terzine Simmetriche (dist. 30)" in diz


def test_analisi_figure_estratto_e_ambo(archivio):
    engine = FormazioniClassicheEngine(archivio)
    # Analisi delle Figure su Bari per Estratto
    res_estratto = engine.analizza_formazioni(
        categoria="Figure (9 da 10 numeri)",
        ruota="BA",
        sorte="Estratto"
    )

    assert len(res_estratto) == 9
    for stat in res_estratto:
        assert isinstance(stat, StatisticaFormazione)
        assert stat.ruota == "BA"
        assert stat.quantita_numeri == 10
        assert stat.frequenza > 0
        assert stat.ritardo_attuale >= 0
        assert stat.ritardo_massimo >= stat.ritardo_attuale
        assert 0.0 <= stat.indice_rs <= 1.0

    # Analisi per Ambo
    res_ambo = engine.analizza_formazioni(
        categoria="Figure (9 da 10 numeri)",
        ruota="BA",
        sorte="Ambo"
    )
    assert len(res_ambo) == 9
    for stat in res_ambo:
        assert stat.sorte == "Ambo"
        assert stat.ritardo_massimo >= stat.ritardo_attuale


def test_analisi_tutte_le_ruote_e_vertibili(archivio):
    engine = FormazioniClassicheEngine(archivio)
    res_vert = engine.analizza_formazioni(
        categoria="Coppie Vertibili (45 coppie)",
        ruota="ALL",
        sorte="Estratto"
    )

    assert len(res_vert) == 45
    primo = res_vert[0]
    assert primo.quantita_numeri == 2
    assert primo.ritardo_massimo >= primo.ritardo_attuale
    assert primo.ruota == "ALL"
