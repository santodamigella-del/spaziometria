"""
tests/test_engines.py
Test unitari per i motori ciclometrico, numeri spia, formule e backtest.
"""

import os
import pytest
from core.archive_loader import ArchiveLoader
from core.models import ArchivioLotto, Estrazione
from engines.cyclometry import CyclometryEngine
from engines.spy_numbers import SpyNumbersEngine
from engines.formulas_sums import FormulaEvaluator, RegolaSommativa, CondizioneRegola
from engines.backtest import BacktestEngine, StatisticheArchivioEngine


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_cyclometry_engine_distanze_e_rettangoli(archivio):
    engine = CyclometryEngine(archivio)

    # Nel file di test al concorso 10005 abbiamo impostato:
    # BA: 10, 40 (distanza 30)
    # CA: 15, 45 (distanza 30)
    segnali_dist = engine.cerca_distanze_uguali(distanza_target=30, ruote=["BA", "CA"])
    assert len(segnali_dist) >= 1

    seg = segnali_dist[0]
    assert 30 in seg.distanze
    assert len(seg.chiusure) > 0
    assert seg.tipo == "Distanze Uguali"

    # Ricerca rettangoli e quadrati
    segnali_rett = engine.cerca_rettangoli_quadrati(ruote=["BA", "CA"])
    assert len(segnali_rett) >= 1


def test_cyclometry_engine_triangoli_e_simmetrie(archivio):
    engine = CyclometryEngine(archivio)
    triangoli = engine.cerca_triangoli(ruote=["BA", "CA"])
    assert isinstance(triangoli, list)

    simmetrie = engine.cerca_simmetrie(ruote=["BA", "CA"])
    assert isinstance(simmetrie, list)

    trapezi = engine.cerca_trapezi(ruote=["BA", "CA"])
    assert isinstance(trapezi, list)


def test_spy_numbers_engine(archivio):
    engine = SpyNumbersEngine(archivio)

    # Nel file di test abbiamo impostato 90 su BA al concorso 10010 e sortita di 45 nei colpi seguenti
    risultato = engine.analizza_spia(
        numero_spia=90,
        ruota_spia="BA",
        ruote_controllo=["BA"],
        posizione=1,
        colpi=9
    )

    assert risultato.totale_casi_trovati >= 1
    assert len(risultato.classifica_ambate) == 90

    # Trova la statistica per il numero 45
    stat_45 = next((s for s in risultato.classifica_ambate if s.numero == 45), None)
    assert stat_45 is not None
    assert stat_45.presenze_totali >= 1
    assert stat_45.casi_positivi >= 1
    assert stat_45.colpo_medio > 0


def test_formulas_sums_engine(archivio):
    # Test parser di espressioni
    termini = FormulaEvaluator.parse_expression("1 BA + 2 MI + 15")
    assert len(termini) == 3
    assert termini[0].ruota == "BA" and termini[0].posizione == 1
    assert termini[1].ruota == "MI" and termini[1].posizione == 2
    assert termini[2].is_costante and termini[2].valore_costante == 15

    # Valutazione su estrazione
    est0 = archivio[0]
    val = FormulaEvaluator.eval_terms(termini, est0)
    assert 1 <= val <= 90

    # Test condizioni
    cond_figura = CondizioneRegola(tipo="figura", ruota_1="BA", pos_1=1, valore_atteso=1)
    # Deve valutare senza eccezioni restituendo un bool
    res_cond = FormulaEvaluator.check_condition(cond_figura, est0)
    assert isinstance(res_cond, bool)

    # Test Regola Sommativa
    regola = RegolaSommativa(
        nome="Regola Test",
        expr_ambata="1 BA + 45",
        ruote_gioco=["BA"]
    )
    prev = regola.applica(est0)
    assert prev is not None
    assert 1 <= prev.ambata <= 90
    assert len(prev.abbinamenti) > 0


def test_backtest_engine(archivio):
    regola = RegolaSommativa(
        nome="Test Sommativa",
        expr_ambata="1 BA + 1",
        ruote_gioco=["BA"],
        usa_vertibile=True,
        usa_diametrale=False
    )
    bt_engine = BacktestEngine(archivio)
    report = bt_engine.esegui_backtest_regola(regola, colpi=5)

    assert report.totale_casi > 0
    assert report.percentuale_successo >= 0.0
    assert len(report.casi) == report.totale_casi


def test_statistiche_archivio_engine(archivio):
    stat_engine = StatisticheArchivioEngine(archivio)
    stats_ba = stat_engine.calcola_statistiche_ruota("BA")

    assert len(stats_ba) == 90
    for st in stats_ba:
        assert 1 <= st.numero <= 90
        assert st.frequenza >= 0
        assert st.ritardo_attuale >= 0
        assert st.ritardo_massimo >= st.ritardo_attuale or st.frequenza > 0
        assert len(st.sortite_per_posizione) == 5
        assert sum(st.sortite_per_posizione) == st.frequenza
