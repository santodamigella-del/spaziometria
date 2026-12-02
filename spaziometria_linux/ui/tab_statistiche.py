"""
ui/tab_statistiche.py
Scheda per le statistiche d'archivio complete: frequenze assolute, ritardi attuali,
ritardi storici massimi e sortite per posizione estrattiva (1°..5°).
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
    QSplitter, Qt, QFileDialog, QMessageBox, QFrame
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from core.math_utils import figura, cadenza, decina
from engines.backtest import StatisticheArchivioEngine, StatisticaNumeroArchivio


class NumericTableWidgetItem(QTableWidgetItem):
    """QTableWidgetItem che consente l'ordinamento numerico corretto."""
    def __init__(self, value: int, display_text: Optional[str] = None):
        super().__init__(display_text if display_text is not None else str(value))
        self.valore = value

    def __lt__(self, other):
        if isinstance(other, NumericTableWidgetItem):
            return self.valore < other.valore
        return super().__lt__(other)


class TabStatistiche(QWidget):
    """Scheda statistiche generali di frequenze e ritardi per ruota."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[StatisticheArchivioEngine] = None
        self.statistiche_correnti: List[StatisticaNumeroArchivio] = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Barra superiore selezione ruota e controlli
        box_ctrl = QGroupBox("Parametri Statistiche Ruota")
        h_ctrl = QHBoxLayout(box_ctrl)

        h_ctrl.addWidget(QLabel("Seleziona Ruota:"))
        self.combo_ruota = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        self.combo_ruota.currentIndexChanged.connect(self.aggiorna_statistiche)
        h_ctrl.addWidget(self.combo_ruota)

        btn_aggiorna = QPushButton("Ricalcola Statistiche")
        btn_aggiorna.clicked.connect(self.aggiorna_statistiche)
        h_ctrl.addWidget(btn_aggiorna)

        btn_esporta = QPushButton("Esporta Statistiche CSV...")
        btn_esporta.clicked.connect(self.esporta_csv)
        h_ctrl.addWidget(btn_esporta)

        h_ctrl.addStretch()
        layout.addWidget(box_ctrl)

        # Schede sintetiche (Top ritardatario, Top frequente)
        self.box_cards = QHBoxLayout()
        self.card_max_rit = self._crea_card("Top Ritardatario Attuale", "-")
        self.card_max_freq = self._crea_card("Top Frequente Assoluto", "-")
        self.card_max_storico = self._crea_card("Record Ritardo Storico", "-")

        self.box_cards.addWidget(self.card_max_rit)
        self.box_cards.addWidget(self.card_max_freq)
        self.box_cards.addWidget(self.card_max_storico)
        layout.addLayout(self.box_cards)

        # Tabella Statistiche 1..90
        self.tabella = QTableWidget()
        self.tabella.setColumnCount(12)
        colonne = [
            "Numero", "Frequenza", "Rit. Attuale", "Rit. Massimo",
            "1° Pos", "2° Pos", "3° Pos", "4° Pos", "5° Pos",
            "Figura", "Cadenza", "Decina"
        ]
        self.tabella.setHorizontalHeaderLabels(colonne)
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella.setSortingEnabled(True)
        self.tabella.setAlternatingRowColors(True)
        layout.addWidget(self.tabella)

        # Stato
        self.lbl_stato = QLabel("Nessun archivio caricato.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def _crea_card(self, titolo: str, testo_val: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("background-color: #21212a; border-radius: 6px; padding: 6px;")
        ly = QVBoxLayout(card)
        ly.setContentsMargins(6, 4, 6, 4)
        ly.setSpacing(2)

        lbl_t = QLabel(titolo)
        lbl_t.setStyleSheet("color: #9e9e9e; font-size: 11px; font-weight: bold;")
        lbl_v = QLabel(testo_val)
        lbl_v.setStyleSheet("color: #00d2ff; font-size: 16px; font-weight: bold;")
        lbl_v.setObjectName("valore")

        ly.addWidget(lbl_t, alignment=Qt.AlignmentFlag.AlignCenter)
        ly.addWidget(lbl_v, alignment=Qt.AlignmentFlag.AlignCenter)
        return card

    def _aggiorna_card(self, card: QFrame, val_str: str, colore: str = "#00d2ff"):
        lbl = card.findChild(QLabel, "valore")
        if lbl:
            lbl.setText(val_str)
            lbl.setStyleSheet(f"color: {colore}; font-size: 16px; font-weight: bold;")

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = StatisticheArchivioEngine(archivio)
        self.aggiorna_statistiche()

    def aggiorna_statistiche(self):
        if not self.archivio or not self.engine:
            self.lbl_stato.setText("Archivio non disponibile.")
            return

        ruota = self.combo_ruota.currentData()
        stats = self.engine.calcola_statistiche_ruota(ruota)
        self.statistiche_correnti = stats

        # Trova top ritardatario, top frequente e max storico
        top_rit = max(stats, key=lambda s: s.ritardo_attuale)
        top_freq = max(stats, key=lambda s: s.frequenza)
        top_storico = max(stats, key=lambda s: s.ritardo_massimo)

        self._aggiorna_card(self.card_max_rit, f"N. {top_rit.numero:02d} ({top_rit.ritardo_attuale} estr.)", "#ff5252")
        self._aggiorna_card(self.card_max_freq, f"N. {top_freq.numero:02d} ({top_freq.frequenza} pres.)", "#00e676")
        self._aggiorna_card(self.card_max_storico, f"N. {top_storico.numero:02d} ({top_storico.ritardo_massimo} estr.)", "#ffab00")

        # Disabilita temporaneamente sorting per velocizzare il caricamento
        self.tabella.setSortingEnabled(False)
        self.tabella.setRowCount(90)

        font_bold = self.font()
        font_bold.setBold(True)

        for row, st in enumerate(stats):
            n = st.numero
            # Numero
            item_n = NumericTableWidgetItem(n, f"{n:02d}")
            item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_n.setFont(font_bold)
            item_n.setForeground(Qt.GlobalColor.cyan)
            self.tabella.setItem(row, 0, item_n)

            # Frequenza
            item_f = NumericTableWidgetItem(st.frequenza)
            item_f.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 1, item_f)

            # Ritardo Attuale
            item_ra = NumericTableWidgetItem(st.ritardo_attuale)
            item_ra.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if st.ritardo_attuale >= 70:
                item_ra.setForeground(Qt.GlobalColor.red)
            self.tabella.setItem(row, 2, item_ra)

            # Ritardo Massimo
            item_rm = NumericTableWidgetItem(st.ritardo_massimo)
            item_rm.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 3, item_rm)

            # Posizioni 1..5
            for p_idx in range(5):
                item_pos = NumericTableWidgetItem(st.sortite_per_posizione[p_idx])
                item_pos.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabella.setItem(row, 4 + p_idx, item_pos)

            # Proprietà numerologiche
            item_fig = NumericTableWidgetItem(figura(n))
            item_fig.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 9, item_fig)

            item_cad = NumericTableWidgetItem(cadenza(n))
            item_cad.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 10, item_cad)

            item_dec = NumericTableWidgetItem(decina(n))
            item_dec.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 11, item_dec)

        self.tabella.setSortingEnabled(True)
        self.lbl_stato.setText(f"Statistiche calcolate per la Ruota di {RUOTE_NOMI.get(ruota, ruota)} su {len(self.archivio)} estrazioni.")

    def esporta_csv(self):
        if not self.statistiche_correnti:
            QMessageBox.information(self, "Esporta", "Nessuna statistica disponibile.")
            return

        ruota = self.combo_ruota.currentData()
        path, _ = QFileDialog.getSaveFileName(self, "Esporta Statistiche", f"statistiche_ruota_{ruota}.csv", "File CSV (*.csv)")
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("Numero;Frequenza;RitardoAttuale;RitardoMassimo;P1;P2;P3;P4;P5;Figura;Cadenza;Decina\n")
                for s in self.statistiche_correnti:
                    n = s.numero
                    p = s.sortite_per_posizione
                    f.write(f"{n};{s.frequenza};{s.ritardo_attuale};{s.ritardo_massimo};{p[0]};{p[1]};{p[2]};{p[3]};{p[4]};{figura(n)};{cadenza(n)};{decina(n)}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")
