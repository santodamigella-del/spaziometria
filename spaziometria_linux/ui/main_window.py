"""
ui/main_window.py
Finestra Principale dell'applicazione Spaziometria Linux.
Gestisce il caricamento degli archivi, la barra di stato, il menu e le schede analitiche.
"""

import os
from typing import Optional
from .qt_compat import (
    QMainWindow, QWidget, QVBoxLayout, QTabWidget, QFileDialog,
    QMessageBox, QStatusBar, QProgressBar, QLabel, QAction, QToolBar,
    QApplication, Qt
)
from core.models import ArchivioLotto
from core.archive_loader import ArchiveLoader
from .tab_archivio import TabArchivio
from .tab_spaziometria import TabSpaziometria
from .tab_spia import TabSpia
from .tab_tecnica_spie import TabTecnicaSpie
from .tab_formule import TabFormule
from .tab_statistiche import TabStatistiche
from .tab_tabellone import TabTabelloneAnalitico
from .tab_formazioni import TabFormazioniClassiche
from .tab_piramide import TabPiramide
from .tab_script import TabScriptTecniche
from .dialog_aggiornamento import DialogAggiornamentoOnline


DARK_STYLESHEET = """
QMainWindow {
    background-color: #121217;
}
QWidget {
    color: #e0e0e0;
    font-family: 'Segoe UI', 'Ubuntu', 'Helvetica Neue', sans-serif;
    font-size: 12px;
}
QTabWidget::pane {
    border: 1px solid #2d2d3a;
    background-color: #181820;
    top: -1px;
}
QTabBar::tab {
    background-color: #1a1a24;
    color: #9e9e9e;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
    font-weight: bold;
}
QTabBar::tab:selected {
    background-color: #262635;
    color: #00d2ff;
    border-bottom: 2px solid #00d2ff;
}
QTabBar::tab:hover:!selected {
    background-color: #22222e;
    color: #ffffff;
}
QGroupBox {
    border: 1px solid #2e2e3e;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: bold;
    color: #00d2ff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
}
QTableWidget {
    background-color: #1a1a24;
    alternate-background-color: #20202d;
    gridline-color: #2b2b3b;
    border: 1px solid #2d2d3a;
    border-radius: 4px;
    selection-background-color: #0277bd;
    selection-color: #ffffff;
}
QHeaderView::section {
    background-color: #262635;
    color: #b0bec5;
    padding: 4px;
    border: 1px solid #2d2d3a;
    font-weight: bold;
}
QPushButton {
    background-color: #2b2b3d;
    color: #ffffff;
    border: 1px solid #3d3d52;
    border-radius: 4px;
    padding: 5px 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #38384f;
    border-color: #00d2ff;
}
QPushButton:pressed {
    background-color: #1d1d2b;
}
QPushButton:disabled {
    background-color: #1e1e28;
    color: #616161;
    border-color: #282836;
}
QLineEdit, QSpinBox, QComboBox {
    background-color: #20202b;
    border: 1px solid #36364a;
    border-radius: 4px;
    padding: 4px 6px;
    color: #ffffff;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #00d2ff;
}
QComboBox QAbstractItemView {
    background-color: #20202b;
    border: 1px solid #36364a;
    selection-background-color: #0277bd;
    selection-color: #ffffff;
}
QSplitter::handle {
    background-color: #262635;
}
QStatusBar {
    background-color: #14141c;
    border-top: 1px solid #232330;
    color: #90a4ae;
}
QToolBar {
    background-color: #181822;
    border-bottom: 1px solid #262635;
    spacing: 6px;
    padding: 4px;
}
"""


class MainWindow(QMainWindow):
    """Finestra principale dell'applicazione Spaziometria Linux."""

    def __init__(self):
        super().__init__()
        self.archivio: Optional[ArchivioLotto] = None
        self.file_archivio_corrente: str = ""

        self.setWindowTitle("Spaziometria Linux — Analisi Ciclometrica, Spaziometrica e Statistica del Lotto")
        self.resize(1320, 840)
        self.setMinimumSize(1000, 680)

        self._init_menu_and_toolbar()
        self._init_tabs()
        self._init_statusbar()

        # Applica foglio di stile
        self.setStyleSheet(DARK_STYLESHEET)

        # Carica automaticamente l'archivio di esempio se presente
        self._carica_archivio_default()

    def _init_menu_and_toolbar(self):
        menubar = self.menuBar()

        # Menu File
        menu_file = menubar.addMenu("&File")

        act_apri = QAction("📁 &Apri Archivio...", self)
        act_apri.setShortcut("Ctrl+O")
        act_apri.triggered.connect(self.apri_file_archivio)
        menu_file.addAction(act_apri)

        act_aggiorna_online = QAction("🌐 &Aggiorna Archivio Online...", self)
        act_aggiorna_online.setShortcut("Ctrl+U")
        act_aggiorna_online.triggered.connect(self.apri_dialog_aggiornamento)
        menu_file.addAction(act_aggiorna_online)

        act_ricarica = QAction("🔄 &Ricarica Archivio", self)
        act_ricarica.setShortcut("F5")
        act_ricarica.triggered.connect(self.ricarica_archivio)
        menu_file.addAction(act_ricarica)

        act_esempio = QAction("📊 Carica Archivio &Esempio", self)
        act_esempio.triggered.connect(self._carica_archivio_default)
        menu_file.addAction(act_esempio)

        menu_file.addSeparator()

        act_esporta = QAction("💾 &Esporta Archivio in CSV...", self)
        act_esporta.setShortcut("Ctrl+S")
        act_esporta.triggered.connect(self.esporta_archivio)
        menu_file.addAction(act_esporta)

        menu_file.addSeparator()

        act_esci = QAction("&Esci", self)
        act_esci.setShortcut("Ctrl+Q")
        act_esci.triggered.connect(self.close)
        menu_file.addAction(act_esci)

        # Menu Strumenti
        menu_tools = menubar.addMenu("&Strumenti")
        act_info_90 = QAction("Regole Matematiche del 90", self)
        act_info_90.triggered.connect(self._mostra_guida_matematica)
        menu_tools.addAction(act_info_90)

        # Menu Aiuto
        menu_help = menubar.addMenu("&Aiuto")
        act_about = QAction("Informazioni su Spaziometria Linux", self)
        act_about.triggered.connect(self._mostra_about)
        menu_help.addAction(act_about)

        # Toolbar rapida
        toolbar = QToolBar("Barra Strumenti Principale", self)
        self.addToolBar(toolbar)

        toolbar.addAction(act_apri)
        toolbar.addAction(act_aggiorna_online)
        toolbar.addAction(act_ricarica)
        toolbar.addAction(act_esempio)
        toolbar.addSeparator()
        toolbar.addAction(act_esporta)

    def _init_tabs(self):
        self.tabs = QTabWidget()

        # Istanziazione delle 10 schede modulari
        self.tab_archivio = TabArchivio(self)
        self.tab_tabellone = TabTabelloneAnalitico(self)
        self.tab_spaziometria = TabSpaziometria(self)
        self.tab_piramide = TabPiramide(self)
        self.tab_formazioni = TabFormazioniClassiche(self)
        self.tab_spia = TabSpia(self)
        self.tab_tecnica_spie = TabTecnicaSpie(self)
        self.tab_script = TabScriptTecniche(self)
        self.tab_formule = TabFormule(self)
        self.tab_statistiche = TabStatistiche(self)

        self.tabs.addTab(self.tab_archivio, "📋 Archivio ed Estrazioni")
        self.tabs.addTab(self.tab_tabellone, "⚡ Tabellone Analitico")
        self.tabs.addTab(self.tab_spaziometria, "⭕ Spaziometria e Ciclometria")
        self.tabs.addTab(self.tab_piramide, "🔺 Piramide a 90")
        self.tabs.addTab(self.tab_formazioni, "🏛️ Formazioni Classiche")
        self.tabs.addTab(self.tab_spia, "🔍 Numeri Spia ed Esiti")
        self.tabs.addTab(self.tab_tecnica_spie, "🎯 Tecnica Spie IA")
        self.tabs.addTab(self.tab_script, "📜 Script & Tecniche")
        self.tabs.addTab(self.tab_formule, "📐 Formule e Backtest")
        self.tabs.addTab(self.tab_statistiche, "📊 Frequenze e Ritardi")

        self.setCentralWidget(self.tabs)

    def _init_statusbar(self):
        status = QStatusBar()
        self.setStatusBar(status)

        self.lbl_status_archivio = QLabel("Nessun archivio caricato.")
        self.lbl_status_archivio.setStyleSheet("color: #00d2ff; font-weight: bold;")
        status.addWidget(self.lbl_status_archivio, 1)

        self.lbl_status_file = QLabel("")
        self.lbl_status_file.setStyleSheet("color: #b0bec5; font-size: 11px;")
        status.addPermanentWidget(self.lbl_status_file)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMaximumWidth(160)
        self.progress_bar.setVisible(False)
        status.addPermanentWidget(self.progress_bar)

    def _carica_archivio_default(self):
        """Tenta di caricare archivio_esempio.csv presente nella cartella data/."""
        cur_dir = os.path.dirname(os.path.abspath(__file__))
        default_csv = os.path.join(os.path.dirname(cur_dir), "data", "archivio_esempio.csv")
        if os.path.exists(default_csv):
            self.carica_file(default_csv, silenzioso=True)

    def apri_dialog_aggiornamento(self):
        """Apre la finestra di dialogo per il download e aggiornamento online."""
        dialog = DialogAggiornamentoOnline(
            archivio_attuale=self.archivio,
            file_salvataggio=self.file_archivio_corrente,
            parent=self
        )
        dialog.archivio_aggiornato.connect(self._on_archivio_aggiornato_online)
        dialog.show()
        return dialog

    def _on_archivio_aggiornato_online(self, nuovo_archivio: ArchivioLotto, count_nuove: int):
        """Gestisce il completamento dell'aggiornamento online rinfrescando tutte le schede."""
        self.archivio = nuovo_archivio
        self.tab_archivio.set_archivio(nuovo_archivio)
        self.tab_tabellone.set_archivio(nuovo_archivio)
        self.tab_spaziometria.set_archivio(nuovo_archivio)
        self.tab_piramide.set_archivio(nuovo_archivio)
        self.tab_formazioni.set_archivio(nuovo_archivio)
        self.tab_spia.set_archivio(nuovo_archivio)
        self.tab_tecnica_spie.set_archivio(nuovo_archivio)
        self.tab_script.set_archivio(nuovo_archivio)
        self.tab_formule.set_archivio(nuovo_archivio)
        self.tab_statistiche.set_archivio(nuovo_archivio)

        d_ini = nuovo_archivio[0].data.strftime("%d/%m/%Y")
        d_fin = nuovo_archivio[-1].data.strftime("%d/%m/%Y")
        self.lbl_status_archivio.setText(
            f"Archivio Aggiornato Online: {len(nuovo_archivio)} estrazioni ({d_ini} - {d_fin}) [+ {count_nuove} nuove]"
        )

    def apri_file_archivio(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleziona File Archivio Lotto",
            "",
            "Archivi Lotto (*.csv *.txt *.tsv);;Tutti i file (*.*)"
        )
        if path:
            self.carica_file(path)

    def ricarica_archivio(self):
        if self.file_archivio_corrente and os.path.exists(self.file_archivio_corrente):
            self.carica_file(self.file_archivio_corrente)
        else:
            QMessageBox.warning(self, "Attenzione", "Nessun percorso di archivio attivo da ricaricare.")

    def carica_file(self, filepath: str, silenzioso: bool = False):
        self.lbl_status_archivio.setText(f"Caricamento in corso: {os.path.basename(filepath)}...")
        QApplication.processEvents()

        archivio, report = ArchiveLoader.load_from_file(filepath)

        if len(archivio) == 0:
            msg = "Impossibile caricare estrazioni dal file selezionato.\n"
            if report.avvisi:
                msg += "\nDettagli errori:\n" + "\n".join(report.avvisi[:5])
            if not silenzioso:
                QMessageBox.critical(self, "Errore Caricamento", msg)
            self.lbl_status_archivio.setText("Errore durante il caricamento.")
            return

        self.archivio = archivio
        self.file_archivio_corrente = filepath

        # Invia archivio a tutte le schede figlie
        self.tab_archivio.set_archivio(archivio)
        self.tab_tabellone.set_archivio(archivio)
        self.tab_spaziometria.set_archivio(archivio)
        self.tab_piramide.set_archivio(archivio)
        self.tab_formazioni.set_archivio(archivio)
        self.tab_spia.set_archivio(archivio)
        self.tab_tecnica_spie.set_archivio(archivio)
        self.tab_script.set_archivio(archivio)
        self.tab_formule.set_archivio(archivio)
        self.tab_statistiche.set_archivio(archivio)

        # Aggiorna indicatore status bar
        d_ini = archivio[0].data.strftime("%d/%m/%Y")
        d_fin = archivio[-1].data.strftime("%d/%m/%Y")
        self.lbl_status_archivio.setText(
            f"Archivio: {len(archivio)} estrazioni ({d_ini} - {d_fin}) | Righe lette: {report.righe_totali}"
        )
        self.lbl_status_file.setText(os.path.basename(filepath))

        if not silenzioso and report.has_warnings and report.righe_ignorate > 0:
            QMessageBox.information(
                self,
                "Caricamento Completato con Avvisi",
                f"Caricate {len(archivio)} estrazioni valide.\n"
                f"Righe scartate o incomplete: {report.righe_ignorate}\n"
                f"Duplicati gestiti: {report.duplicati_trovati}"
            )

    def esporta_archivio(self):
        if not self.archivio or len(self.archivio) == 0:
            QMessageBox.warning(self, "Attenzione", "Nessun archivio caricato da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Esporta Archivio Lotto", "archivio_esportato.csv", "File CSV (*.csv)")
        if not path:
            return

        ok = ArchiveLoader.export_to_csv(self.archivio, path)
        if ok:
            QMessageBox.information(self, "Esportazione Riuscita", f"Archivio esportato con successo in:\n{path}")
        else:
            QMessageBox.critical(self, "Errore", "Si è verificato un errore durante l'esportazione.")

    def _mostra_guida_matematica(self):
        info_text = (
            "<h3>Fondamenti Matematici del 90 per Ciclometria e Spaziometria</h3>"
            "<p><b>Distanza Ciclometrica:</b> dist(a,b) = min(|a-b|, 90-|a-b|). Varia tra 0 e 45.</p>"
            "<p><b>Figura (1..9):</b> Riduzione numerologica ricorsiva delle cifre: (n-1)%9 + 1.</p>"
            "<p><b>Cadenza (0..9):</b> n % 10 (ultima cifra).</p>"
            "<p><b>Decina Naturale (1..9):</b> 1-10 (decina 1), 11-20 (decina 2), ..., 81-90 (decina 9).</p>"
            "<p><b>Vertibile:</b> Inversione bidirezionale delle cifre (Gemelli 11&harr;19..88&harr;89, Numeretti 1..9 &harr; 10..90).</p>"
            "<p><b>Diametrale:</b> Numero a distanza 45 (n + 45 se &le; 45, altrimenti n - 45).</p>"
            "<p><b>Diametrale in Decina:</b> Spostamento di 5 unit&agrave; nella medesima decina (+/- 5).</p>"
            "<p><b>Complemento a 90:</b> 90 - n (con 90&harr;90).</p>"
            "<p><b>Complemento a 91:</b> 91 - n.</p>"
        )
        QMessageBox.information(self, "Regole Matematiche del 90", info_text)

    def _mostra_about(self):
        about_text = (
            "<h2>Spaziometria Linux</h2>"
            "<p>Applicazione desktop professionale per l'analisi spaziometrica, ciclometrica, "
            "statistica e sommativa delle estrazioni del Lotto (1..90).</p>"
            "<p>Sviluppata in Python 3.11+ con PyQt6/PySide6 ed architettura rigorosamente modulare.</p>"
            "<p>Caratteristiche principali:</p>"
            "<ul>"
            "<li>Cerchio ciclometrico interattivo ad alta risoluzione con QPainter</li>"
            "<li>Ricerca figure geometriche: triangoli, rettangoli, quadrati, simmetrie, trapezi</li>"
            "<li>Analisi avanzata numeri spia ed esiti a N colpi</li>"
            "<li>Costruttore regole sommative e motore di backtest storico con metriche KPI</li>"
            "<li>Statistiche complete di frequenza, ritardo attuale e ritardo massimo</li>"
            "</ul>"
        )
        QMessageBox.about(self, "Informazioni su Spaziometria Linux", about_text)
