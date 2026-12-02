"""
tests/test_spy_technique.py
Test unitari sul motore della Tecnica Spie avanzata (Ciclometria & IA, 5-10 numeri).
"""

import os
import datetime
import pytest
from core.archive_loader import ArchiveLoader
from core.models import ArchivioLotto
from engines.spy_technique import (
    TecnicaSpieIAEngine, RisultatoTecnicaSpieIA, RisultatoVerifica2Tempi
)


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_tecnica_spie_ia_calcolo_5_e_10_numeri(archivio):
    engine = TecnicaSpieIAEngine(archivio)

    # Test con K = 5 numeri
    res5 = engine.elabora_tecnica(
        numero_spia=90,
        ruota_spia="BA",
        ruote_gioco=["BA"],
        colpi=9,
        k_numeri=5
    )

    assert isinstance(res5, RisultatoTecnicaSpieIA)
    assert res5.numero_spia == 90
    assert res5.k_numeri == 5
    assert len(res5.numeri_consigliati) == 5

    # Verifica ordinamento per score decrescente
    scores = [x.score_totale for x in res5.numeri_consigliati]
    assert scores == sorted(scores, reverse=True)

    # Test con K = 10 numeri
    res10 = engine.elabora_tecnica(
        numero_spia=90,
        ruota_spia="BA",
        ruote_gioco=["BA"],
        colpi=9,
        k_numeri=10
    )
    assert len(res10.numeri_consigliati) == 10

    # Verifica dettagli analitici
    primo = res10.numeri_consigliati[0]
    assert 1 <= primo.numero <= 90
    assert primo.score_frequenza >= 0.0
    assert primo.score_ciclometria >= 0.0
    assert primo.score_ia_anomalia >= 0.0
    assert isinstance(primo.relazione_ciclometrica, str)


def test_tecnica_spie_con_ruota_nazionale(archivio):
    engine = TecnicaSpieIAEngine(archivio)

    # Test sulla Ruota Nazionale (NZ)
    res_nz = engine.elabora_tecnica(
        numero_spia=10,
        ruota_spia="NZ",
        ruote_gioco=["NZ"],
        colpi=6,
        k_numeri=7
    )

    assert res_nz.ruota_spia == "NZ"
    assert res_nz.k_numeri == 7
    assert len(res_nz.numeri_consigliati) == 7


def test_tecnica_spie_resoconto_e_casi_colorazione(archivio):
    engine = TecnicaSpieIAEngine(archivio)
    res = engine.elabora_tecnica(
        numero_spia=90,
        ruota_spia="BA",
        ruote_gioco=["BA"],
        colpi=9,
        k_numeri=5
    )

    assert res.totale_casi >= 1
    assert len(res.casi) == res.totale_casi

    # Verifica presenza estrazioni per il quadro colorato
    primo_caso = res.casi[0]
    assert primo_caso.id_concorso > 0
    assert isinstance(primo_caso.data_spia, datetime.date)
    assert len(primo_caso.estrazioni_colpi) > 0

    # Verifica che i 5 estratti di ogni colpo siano corretti
    for colpo_num, conc_id, d, r, nums in primo_caso.estrazioni_colpi:
        assert len(nums) == 5
        assert all(1 <= n <= 90 for n in nums)


def test_tecnica_spie_multi_periodo(archivio):
    """Verifica che elabora_tecnica_multi_periodo restituisca struttura corretta con periodi multipli."""
    from datetime import date
    engine = TecnicaSpieIAEngine(archivio)

    # Prendi le date dell'archivio e suddividile in due sotto-periodi
    d_min = archivio[0].data
    d_max = archivio[-1].data
    import datetime
    meta = d_min + datetime.timedelta(days=(d_max - d_min).days // 2)

    periodi = [(d_min, meta), (meta, d_max)]

    dati = engine.elabora_tecnica_multi_periodo(
        numero_spia=90,
        ruota_spia="BA",
        ruote_gioco=["BA"],
        periodi=periodi,
        colpi=6,
        k_numeri=5
    )

    assert "periodi" in dati
    assert "globale" in dati
    assert "confronto" in dati

    # Deve esserci il risultato globale
    glob = dati["globale"]
    assert isinstance(glob, RisultatoTecnicaSpieIA)
    assert len(glob.numeri_consigliati) == 5

    # Confronto deve avere un'entry per ogni numero consigliato
    assert len(dati["confronto"]) == 5

    # Ogni entry del confronto deve avere presenze_per_periodo con lunghezza = numero periodi effettivi
    for riga in dati["confronto"]:
        assert "numero" in riga
        assert "score_globale" in riga
        assert "presenze_per_periodo" in riga
        # Le presenze devono essere >= numero periodi con occorrenze
        assert len(riga["presenze_per_periodo"]) <= len(periodi)


def test_tecnica_spie_multi_periodo_fallback_singolo(archivio):
    """Con periodi=None il metodo usa il periodo intero come fallback senza errori."""
    engine = TecnicaSpieIAEngine(archivio)
    dati = engine.elabora_tecnica_multi_periodo(
        numero_spia=1,
        ruota_spia="MI",
        ruote_gioco=["MI"],
        periodi=None,
        colpi=5,
        k_numeri=5
    )
    assert "globale" in dati
    assert isinstance(dati["globale"], RisultatoTecnicaSpieIA)


def test_tecnica_spie_due_tempi_verifica_attendibilita(archivio):
    """
    Verifica il calcolo a 2 Tempi:
    - Tempo 1 (Studio): ricava il pronostico storico (5..10 numeri)
    - Tempo 2 (Verifica Attendibilità): testa i numeri fuori campione calcolando attendibilità reale e dettagli casi.
    """
    engine = TecnicaSpieIAEngine(archivio)
    tot = len(archivio)
    assert tot >= 10

    # Suddividiamo l'archivio: primi 70% estrazioni = Studio T1, restanti 30% = Verifica T2
    idx_split = int(tot * 0.70)
    p_studio = (archivio[0].data, archivio[idx_split].data)
    p_verifica = (archivio[idx_split].data, archivio[-1].data)

    res_2t = engine.elabora_tecnica_due_tempi(
        numero_spia=90,
        ruota_spia="BA",
        ruote_gioco=["BA"],
        periodo_studio=p_studio,
        periodo_verifica=p_verifica,
        colpi=9,
        k_numeri=6
    )

    assert isinstance(res_2t, RisultatoVerifica2Tempi)
    assert res_2t.risultato_studio_t1.k_numeri == 6
    assert len(res_2t.risultato_studio_t1.numeri_consigliati) == 6
    assert res_2t.periodo_studio == p_studio
    assert res_2t.periodo_verifica == p_verifica

    # Statistiche T2
    assert res_2t.totale_casi_t2 >= 0
    assert 0.0 <= res_2t.percentuale_attendibilita_t2 <= 100.0
    assert isinstance(res_2t.giudizio_attendibilita, str)
    assert len(res_2t.casi_t2) == res_2t.totale_casi_t2

    # Verifica struttura casi T2
    for c in res_2t.casi_t2:
        assert c.id_concorso > 0
        assert len(c.numeri_in_gioco) == 6
        assert all(1 <= n <= 90 for n in c.numeri_in_gioco)
        assert c.esito is not None
