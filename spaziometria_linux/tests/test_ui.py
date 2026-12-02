"""
tests/test_ui.py
Test di inizializzazione e interazione della GUI in modalità headless.
"""

import os
import pytest

# Imposta piattaforma offscreen per Qt in ambienti CI o senza server X attivo
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from ui.qt_compat import QApplication
from ui.main_window import MainWindow
from ui.widget_cerchio import CerchioCiclometricoWidget
from core.archive_loader import ArchiveLoader


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_widget_cerchio(qapp):
    widget = CerchioCiclometricoWidget()
    widget.resize(500, 500)

    # Imposta triangolo
    widget.imposta_figura(vertici=[10, 40, 70], chiusure=[25], distanze=[30, 30, 30], titolo="Equilatero")
    assert len(widget.numeri_vertici) == 3
    assert len(widget.numeri_chiusura) == 1

    # Toggle orario
    widget.toggle_orario()
    assert not widget.orario

    # Pulisci
    widget.pulisci()
    assert len(widget.numeri_vertici) == 0


def test_main_window_and_tabs(qapp):
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    window = MainWindow()

    # Verifica che le 10 schede siano state create
    assert window.tabs.count() == 10
    assert window.tab_archivio is not None
    assert window.tab_tabellone is not None
    assert window.tab_spaziometria is not None
    assert window.tab_piramide is not None
    assert window.tab_formazioni is not None
    assert window.tab_spia is not None
    assert window.tab_tecnica_spie is not None
    assert window.tab_script is not None
    assert window.tab_formule is not None
    assert window.tab_statistiche is not None

    # Carica archivio di esempio
    window.carica_file(sample_path, silenzioso=True)
    assert window.archivio is not None
    assert len(window.archivio) > 0

    # Verifica interazione scheda Piramide a 90
    window.tab_piramide.calcola_piramide()
    assert window.tab_piramide.ultima_piramide is not None
    assert window.tab_piramide.ultima_piramide.vertice > 0
    assert window.tab_piramide.tabella_livelli.rowCount() > 0
    # Navigazione indietro/avanti nelle estrazioni (regression test crash)
    conc_prima = window.tab_piramide.spin_concorso.value()
    window.tab_piramide._vai_indietro()
    assert window.tab_piramide.spin_concorso.value() < conc_prima
    window.tab_piramide._vai_avanti()
    assert window.tab_piramide.spin_concorso.value() == conc_prima

    # Verifica interazione scheda Tabellone Analitico
    window.tab_tabellone.calcola_tabellone()
    assert window.tab_tabellone.ultimo_risultato is not None
    assert len(window.tab_tabellone.ultimo_risultato.tabelloni_ruote) > 0
    # Cambio ruota e navigazione
    window.tab_tabellone.combo_ruota.setCurrentIndex(1)  # Bari
    assert window.tab_tabellone.tabella_tabellone.rowCount() > 0
    window.tab_tabellone._vai_indietro()
    window.tab_tabellone._vai_avanti()

    # Verifica interazione scheda Formazioni Classiche
    window.tab_formazioni.elabora_statistiche()
    assert len(window.tab_formazioni.statistiche_correnti) > 0
    assert window.tab_formazioni.tabella.rowCount() > 0

    # Verifica interazione scheda spaziometria
    window.tab_spaziometria.esegui_scansione()
    assert len(window.tab_spaziometria.segnali_trovati) >= 0

    # Verifica interazione scheda numeri spia
    window.tab_spia.spin_spia1.setValue(90)
    window.tab_spia.esegui_analisi()
    assert window.tab_spia.ultimo_risultato is not None

    # Verifica interazione scheda tecnica spie IA (5..10 numeri)
    window.tab_tecnica_spie.spin_spia.setValue(90)
    window.tab_tecnica_spie.spin_k_numeri.setValue(7)
    window.tab_tecnica_spie.esegui_tecnica()
    assert window.tab_tecnica_spie.ultimo_risultato is not None
    assert len(window.tab_tecnica_spie.ultimo_risultato.numeri_consigliati) == 7

    # Verifica calcolo a 2 Tempi (Studio & Verifica Attendibilità)
    window.tab_tecnica_spie.esegui_tecnica_2tempi()
    assert window.tab_tecnica_spie.ultimo_risultato_2tempi is not None
    assert window.tab_tecnica_spie.ultimo_risultato_2tempi.totale_casi_t2 >= 0

    # Verifica interazione scheda Script & Tecniche
    window.tab_script.esegui_script()
    assert window.tab_script.ultimo_risultato is not None
    assert window.tab_script.ultimo_risultato.successo is True

    # Verifica interazione scheda formule backtest
    window.tab_formule.txt_ambata.setText("1 BA + 45")
    window.tab_formule.esegui_backtest()
    assert window.tab_formule.ultimo_report is not None

    # Verifica scheda statistiche
    window.tab_statistiche.aggiorna_statistiche()
    assert len(window.tab_statistiche.statistiche_correnti) == 90

    # Verifica apertura dialog aggiornamento online
    dlg = window.apri_dialog_aggiornamento()
    if dlg is not None:
        dlg.close()

    window.close()
