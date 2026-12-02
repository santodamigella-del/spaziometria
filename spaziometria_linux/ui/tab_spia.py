"""
ui/tab_spia.py
Scheda per l'analisi statistica dei Numeri Spia e Ambi Spia,
con calcolo presenze, frequenze percentuali e colpo medio di sortita su N colpi.
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.spy_numbers import SpyNumbersEngine, RisultatoAnalisiSpia


class TabSpia(QWidget):
    """Scheda di analisi dei numeri spia e ambi spia storici."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[SpyNumbersEngine] = None
        self.ultimo_risultato: Optional[RisultatoAnalisiSpia] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Pannello Form Configurazione
        box_form = QGroupBox("Configurazione Numero o Ambo Spia")
        grid_form = QGridLayout(box_form)

        # Modalità Spia
        grid_form.addWidget(QLabel("Tipo Spia:"), 0, 0)
        self.combo_tipo_spia = QComboBox()
        self.combo_tipo_spia.addItems(["Numero Singolo (Ambata)", "Ambo Spia (2 Numeri)"])
        self.combo_tipo_spia.currentIndexChanged.connect(self._on_tipo_spia_changed)
        grid_form.addWidget(self.combo_tipo_spia, 0, 1)

        # Numero Spia 1
        self.lbl_spia1 = QLabel("Numero Spia 1:")
        grid_form.addWidget(self.lbl_spia1, 0, 2)
        self.spin_spia1 = QSpinBox()
        self.spin_spia1.setRange(1, 90)
        self.spin_spia1.setValue(90)
        grid_form.addWidget(self.spin_spia1, 0, 3)

        # Numero Spia 2 (Ambo)
        self.lbl_spia2 = QLabel("Numero Spia 2:")
        grid_form.addWidget(self.lbl_spia2, 0, 4)
        self.spin_spia2 = QSpinBox()
        self.spin_spia2.setRange(1, 90)
        self.spin_spia2.setValue(1)
        self.spin_spia2.setEnabled(False)
        grid_form.addWidget(self.spin_spia2, 0, 5)

        # Posizione determinata
        grid_form.addWidget(QLabel("Posizione Estratto:"), 1, 0)
        self.combo_pos = QComboBox()
        self.combo_pos.addItem("Qualsiasi Posizione (1°..5°)", None)
        for p in range(1, 6):
            self.combo_pos.addItem(f"{p}° Estratto Determinato", p)
        grid_form.addWidget(self.combo_pos, 1, 1)

        # Ruota Spia
        grid_form.addWidget(QLabel("Ruota Spia:"), 1, 2)
        self.combo_ruota_spia = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota_spia.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_ruota_spia, 1, 3)

        # Ruota di Controllo
        grid_form.addWidget(QLabel("Ruota di Controllo:"), 1, 4)
        self.combo_ruota_ctrl = QComboBox()
        self.combo_ruota_ctrl.addItem("Stessa Ruota della Spia", "STESSA")
        self.combo_ruota_ctrl.addItem("TUTTE LE RUOTE", "ALL")
        for r in RUOTE_STANDARD:
            self.combo_ruota_ctrl.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_ruota_ctrl, 1, 5)

        # Finestra Colpi N
        grid_form.addWidget(QLabel("Finestra Colpi Successivi:"), 2, 0)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 24)
        self.spin_colpi.setValue(9)
        grid_form.addWidget(self.spin_colpi, 2, 1)

        # Pulsanti
        btn_layout = QHBoxLayout()
        self.btn_elabora = QPushButton("Elabora Statistica Spia")
        self.btn_elabora.setStyleSheet("background-color: #1976d2; color: white; font-weight: bold; padding: 6px 14px;")
        self.btn_elabora.clicked.connect(self.esegui_analisi)
        btn_layout.addWidget(self.btn_elabora)

        self.btn_esporta = QPushButton("Esporta Classifica CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        btn_layout.addWidget(self.btn_esporta)

        grid_form.addLayout(btn_layout, 2, 2, 1, 4)
        layout.addWidget(box_form)

        # Schede dei risultati
        self.tabs_risultati = QTabWidget()

        # Tab 1: Classifica Ambate
        self.tabella_ambate = QTableWidget()
        self.tabella_ambate.setColumnCount(6)
        self.tabella_ambate.setHorizontalHeaderLabels([
            "Numero", "Presenze Totali", "Casi Positivi", "% Sortita (Esito)", "Colpo Medio", "Ritardo Attuale"
        ])
        self.tabella_ambate.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_ambate.setAlternatingRowColors(True)
        self.tabs_risultati.addTab(self.tabella_ambate, "Classifica Ambate più Frequenti")

        # Tab 2: Classifica Ambi
        self.tabella_ambi = QTableWidget()
        self.tabella_ambi.setColumnCount(5)
        self.tabella_ambi.setHorizontalHeaderLabels([
            "Ambo", "Presenze Totali", "Casi Positivi", "% Esito", "Colpo Medio"
        ])
        self.tabella_ambi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_ambi.setAlternatingRowColors(True)
        self.tabs_risultati.addTab(self.tabella_ambi, "Migliori Ambi Usciti")

        # Tab 3: Occorrenze Storiche
        self.tabella_casi = QTableWidget()
        self.tabella_casi.setColumnCount(5)
        self.tabella_casi.setHorizontalHeaderLabels([
            "Concorso", "Data Spia", "Ruota", "Posizione", "Estratti nei Colpi Successivi"
        ])
        self.tabella_casi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tabella_casi.setAlternatingRowColors(True)
        self.tabs_risultati.addTab(self.tabella_casi, "Dettaglio Eventi Storici Spia")

        layout.addWidget(self.tabs_risultati)

        # Riepilogo / StatusBar locale
        self.lbl_riepilogo = QLabel("Nessuna statistica calcolata.")
        self.lbl_riepilogo.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_riepilogo)

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = SpyNumbersEngine(archivio)
        self.lbl_riepilogo.setText(f"Archivio pronto con {len(archivio)} estrazioni.")

    def _on_tipo_spia_changed(self, idx: int):
        is_ambo = (idx == 1)
        self.spin_spia2.setEnabled(is_ambo)
        self.combo_pos.setEnabled(not is_ambo)

    def esegui_analisi(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        is_ambo = (self.combo_tipo_spia.currentIndex() == 1)
        spia1 = self.spin_spia1.value()
        spia2 = self.spin_spia2.value()
        r_spia = self.combo_ruota_spia.currentData()
        ctrl_mode = self.combo_ruota_ctrl.currentData()
        pos = self.combo_pos.currentData()
        colpi = self.spin_colpi.value()

        if ctrl_mode == "STESSA":
            ruote_ctrl = [r_spia]
        elif ctrl_mode == "ALL":
            ruote_ctrl = RUOTE_STANDARD.copy()
        else:
            ruote_ctrl = [ctrl_mode]

        self.btn_elabora.setEnabled(False)
        self.lbl_riepilogo.setText("Elaborazione statistica in corso...")

        try:
            if is_ambo:
                res = self.engine.analizza_ambo_spia(
                    n1=spia1,
                    n2=spia2,
                    ruota_spia=r_spia,
                    ruote_controllo=ruote_ctrl,
                    colpi=colpi
                )
            else:
                res = self.engine.analizza_spia(
                    numero_spia=spia1,
                    ruota_spia=r_spia,
                    ruote_controllo=ruote_ctrl,
                    posizione=pos,
                    colpi=colpi
                )

            self.ultimo_risultato = res
            self._visualizza_risultati(res)
            self.lbl_riepilogo.setText(
                f"Spia {res.spia} su {res.ruota_spia} -> {res.totale_casi_trovati} casi storici "
                f"({res.totale_casi_valutati} completati nei {colpi} colpi)."
            )
        finally:
            self.btn_elabora.setEnabled(True)

    def _visualizza_risultati(self, res: RisultatoAnalisiSpia):
        font_bold = self.font()
        font_bold.setBold(True)

        # 1. Popola Classifica Ambate
        self.tabella_ambate.setRowCount(len(res.classifica_ambate))
        for row, st in enumerate(res.classifica_ambate):
            item_num = QTableWidgetItem(f"{st.numero:02d}")
            item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_num.setFont(font_bold)
            item_num.setForeground(Qt.GlobalColor.cyan)
            self.tabella_ambate.setItem(row, 0, item_num)

            item_pres = QTableWidgetItem(str(st.presenze_totali))
            item_pres.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambate.setItem(row, 1, item_pres)

            item_casi = QTableWidgetItem(f"{st.casi_positivi} / {res.totale_casi_valutati}")
            item_casi.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambate.setItem(row, 2, item_casi)

            item_pct = QTableWidgetItem(f"{st.percentuale_esito:.1f}%")
            item_pct.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if st.percentuale_esito >= 70:
                item_pct.setForeground(Qt.GlobalColor.green)
            self.tabella_ambate.setItem(row, 3, item_pct)

            item_colpo = QTableWidgetItem(f"{st.colpo_medio:.1f}")
            item_colpo.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambate.setItem(row, 4, item_colpo)

            item_rit = QTableWidgetItem(str(st.ritardo_attuale))
            item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambate.setItem(row, 5, item_rit)

        # 2. Popola Classifica Ambi
        self.tabella_ambi.setRowCount(len(res.classifica_ambi))
        for row, am in enumerate(res.classifica_ambi):
            item_a = QTableWidgetItem(f"{am.ambo[0]:02d} - {am.ambo[1]:02d}")
            item_a.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambi.setItem(row, 0, item_a)

            item_p = QTableWidgetItem(str(am.presenze_totali))
            item_p.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambi.setItem(row, 1, item_p)

            item_c = QTableWidgetItem(str(am.casi_positivi))
            item_c.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambi.setItem(row, 2, item_c)

            item_pct = QTableWidgetItem(f"{am.percentuale_esito:.1f}%")
            item_pct.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambi.setItem(row, 3, item_pct)

            item_m = QTableWidgetItem(f"{am.colpo_medio:.1f}")
            item_m.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_ambi.setItem(row, 4, item_m)

        # 3. Popola Tabella Casi Storici
        self.tabella_casi.setRowCount(len(res.occorrenze))
        for row, occ in enumerate(reversed(res.occorrenze)):
            self.tabella_casi.setItem(row, 0, QTableWidgetItem(str(occ.id_concorso)))
            self.tabella_casi.setItem(row, 1, QTableWidgetItem(occ.data.strftime("%d/%m/%Y")))
            self.tabella_casi.setItem(row, 2, QTableWidgetItem(occ.ruota))
            pos_str = f"{occ.posizione}°" if occ.posizione > 0 else "Ambo"
            self.tabella_casi.setItem(row, 3, QTableWidgetItem(pos_str))

            esiti_str_list = []
            for c_num, nums in occ.esiti_colpi:
                esiti_str_list.append(f"C{c_num}: [{' '.join(f'{n:02d}' for n in nums)}]")
            txt_esiti = " | ".join(esiti_str_list) if esiti_str_list else "In corso (colpi non ancora estratti)"
            self.tabella_casi.setItem(row, 4, QTableWidgetItem(txt_esiti))

    def esporta_csv(self):
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Esporta", "Nessuna analisi da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Esporta Classifica Spia", f"statistica_spia_{self.ultimo_risultato.spia}.csv", "File CSV (*.csv)")
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("Numero;PresenzeTotali;CasiPositivi;PercentualeEsito;ColpoMedio;RitardoAttuale\n")
                for st in self.ultimo_risultato.classifica_ambate:
                    f.write(f"{st.numero};{st.presenze_totali};{st.casi_positivi};{st.percentuale_esito};{st.colpo_medio};{st.ritardo_attuale}\n")
            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")
