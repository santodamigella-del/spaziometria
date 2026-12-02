"""
tests/test_tabellone_analitico.py
Test unitari sul motore del Tabellone Analitico, Sincronismi e Isocronie.
"""

import os
import pytest
from core.archive_loader import ArchiveLoader
from core.models import ArchivioLotto, RUOTE_STANDARD
from engines.tabellone_analitico import (
    TabelloneAnaliticoEngine, RisultatoTabelloneAnalitico, Sincronismo
)


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_tabellone_analitico_calcolo_base(archivio):
    engine = TabelloneAnaliticoEngine(archivio)
    risultato = engine.calcola_tabellone()

    assert isinstance(risultato, RisultatoTabelloneAnalitico)
    assert risultato.id_concorso_rif == archivio[-1].id_concorso
    assert risultato.data_rif == archivio[-1].data

    # Verifica che tutte le 11 ruote siano presenti
    for r in RUOTE_STANDARD:
        assert r in risultato.tabelloni_ruote
        tab_r = risultato.tabelloni_ruote[r]
        assert tab_r.ruota == r
        assert len(tab_r.righe) > 0

        # Verifica unicità assoluta: nessun numero duplicato per ruota
        numeri_trovati = set()
        for riga in tab_r.righe:
            for n in riga.numeri_vivi:
                assert 1 <= n <= 90
                assert n not in numeri_trovati, f"Numero {n} duplicato sul tabellone di {r}!"
                numeri_trovati.add(n)

        # Il totale numeri posizionati deve coincidere con la lunghezza del set
        assert len(numeri_trovati) == tab_r.totale_numeri_posizionati


def test_ritardo_zero_estrazione_riferimento(archivio):
    engine = TabelloneAnaliticoEngine(archivio)
    risultato = engine.calcola_tabellone()

    ultima_est = archivio[-1]
    for r in RUOTE_STANDARD:
        tab_r = risultato.tabelloni_ruote[r]
        riga_0 = tab_r.righe[0]
        estratti_veri = list(ultima_est.get_numeri(r))

        if len(estratti_veri) == 5:
            # Se la ruota era presente all'ultima estrazione, deve essere a ritardo 0
            assert riga_0.ritardo == 0
            assert riga_0.id_concorso == ultima_est.id_concorso
            assert riga_0.data_concorso == ultima_est.data
            assert riga_0.numeri_posizioni == estratti_veri
            assert riga_0.quantita_vivi == 5
            assert riga_0.is_sincrono is True
        else:
            # Altrimenti il ritardo è > 0 (es. ruota non compilata nelle ultimissime estrazioni)
            assert riga_0.ritardo > 0
            assert riga_0.quantita_vivi > 0


def test_sincronismi_e_isocronie(archivio):
    engine = TabelloneAnaliticoEngine(archivio)
    risultato = engine.calcola_tabellone()

    # Verifica sincronismi
    assert len(risultato.tutti_sincronismi) > 0
    primo_sinc = risultato.tutti_sincronismi[0]
    assert isinstance(primo_sinc, Sincronismo)
    assert len(primo_sinc.numeri) >= 2
    assert primo_sinc.ritardo >= 0
    assert primo_sinc.ruota in RUOTE_STANDARD

    # Verifica che i sincronismi siano ordinati per ritardo decrescente
    ritardi_sinc = [s.ritardo for s in risultato.tutti_sincronismi]
    assert ritardi_sinc == sorted(ritardi_sinc, reverse=True)

    # Verifica isocronie
    for iso in risultato.isocronie:
        assert iso["ritardo"] > 0
        assert len(iso["ruote"]) >= 2
        assert iso["totale_numeri"] >= 2


def test_tabellone_storico_a_ritroso(archivio):
    engine = TabelloneAnaliticoEngine(archivio)
    # Calcola il tabellone a metà archivio
    meta_idx = len(archivio) // 2
    est_meta = archivio[meta_idx]

    risultato = engine.calcola_tabellone(id_concorso_o_idx=est_meta.id_concorso)
    assert risultato.id_concorso_rif == est_meta.id_concorso
    assert risultato.data_rif == est_meta.data

    # Al ritardo 0 ci devono essere i numeri di est_meta
    tab_ba = risultato.tabelloni_ruote["BA"]
    riga_0 = tab_ba.righe[0]
    assert riga_0.ritardo == 0
    assert riga_0.numeri_posizioni == list(est_meta.get_numeri("BA"))
