"""
ui/tab_formule.py
Costruttore interattivo di formule sommative, differenziali, condizioni
e simulazione storica automatica (Backtest) con indicatori di prestazione.
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QSpinBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QSplitter, Qt, QFileDialog, QMessageBox, QFrame
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.formulas_sums import RegolaSommativa, CondizioneRegola, FormulaEvaluator
from engines.backtest import BacktestEngine, ReportBacktest


class TabFormule(QWidget):
    """Scheda per la creazione di algoritmi sommativi e retro-test storici."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[BacktestEngine] = None
        self.ultimo_report: Optional[ReportBacktest] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Pannello Costruttore Formule
        box_form = QGroupBox("Costruttore Regola Sommativa e Condizioni")
        grid_form = QGridLayout(box_form)

        # Nome Regola
        grid_form.addWidget(QLabel("Nome Algoritmo:"), 0, 0)
        self.txt_nome = QLineEdit("Formula Sommativa Personalizzata")
        grid_form.addWidget(self.txt_nome, 0, 1, 1, 2)

        # Ruota di Gioco
        grid_form.addWidget(QLabel("Ruota/e di Gioco:"), 0, 3)
        self.combo_ruota_gioco = QComboBox()
        self.combo_ruota_gioco.addItem("Bari (BA)", ["BA"])
        self.combo_ruota_gioco.addItem("Bari - Cagliari (BA-CA)", ["BA", "CA"])
        self.combo_ruota_gioco.addItem("TUTTE LE RUOTE", RUOTE_STANDARD)
        for r in RUOTE_STANDARD:
            if r != "BA":
                self.combo_ruota_gioco.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", [r])
        grid_form.addWidget(self.combo_ruota_gioco, 0, 4, 1, 2)

        # Espressione Ambata
        grid_form.addWidget(QLabel("Formula Ambata:"), 1, 0)
        self.txt_ambata = QLineEdit("1 BA + 5 VE + 45")
        grid_form.addWidget(self.txt_ambata, 1, 1, 1, 3)

        # Presets rapidi
        combo_preset = QComboBox()
        combo_preset.addItem("Esempi Formule Classiche...")
        combo_preset.addItem("1° BA + 5° VE + 45")
        combo_preset.addItem("1° BA + 2° BA + 10")
        combo_preset.addItem("1° BA - 5° FI + 90")
        combo_preset.addItem("1° MI + 3° NA + 1")
        combo_preset.currentIndexChanged.connect(self._on_preset_selected)
        grid_form.addWidget(combo_preset, 1, 4, 1, 2)

        # Abbinamenti facoltativi
        grid_form.addWidget(QLabel("Formule Abbinamenti:"), 2, 0)
        self.txt_abbinamenti = QLineEdit("1 BA + 10")
        self.txt_abbinamenti.setPlaceholderText("Es. 1 BA + 10, 5 VE + 20 (opzionali separati da virgola)")
        grid_form.addWidget(self.txt_abbinamenti, 2, 1, 1, 3)

        # Opzioni vertibile / diametrale
        self.chk_vertibile = QCheckBox("Includi Vertibile Ambata")
        self.chk_vertibile.setChecked(True)
        grid_form.addWidget(self.chk_vertibile, 2, 4)

        self.chk_diametrale = QCheckBox("Includi Diametrale (+45)")
        self.chk_diametrale.setChecked(False)
        grid_form.addWidget(self.chk_diametrale, 2, 5)

        # Box Condizioni
        grid_form.addWidget(QLabel("Condizione Attivazione:"), 3, 0)
        self.combo_cond_tipo = QComboBox()
        self.combo_cond_tipo.addItems(["Nessuna Condizione (Sempre Attiva)", "Figura", "Cadenza", "Decina", "Parità", "Distanza"])
        self.combo_cond_tipo.currentIndexChanged.connect(self._on_cond_tipo_changed)
        grid_form.addWidget(self.combo_cond_tipo, 3, 1)

        self.combo_cond_r1 = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_cond_r1.addItem(r, r)
        grid_form.addWidget(self.combo_cond_r1, 3, 2)

        self.spin_cond_pos1 = QSpinBox()
        self.spin_cond_pos1.setRange(1, 5)
        self.spin_cond_pos1.setPrefix("Pos: ")
        grid_form.addWidget(self.spin_cond_pos1, 3, 3)

        self.combo_cond_op = QComboBox()
        self.combo_cond_op.addItems(["==", "!="])
        grid_form.addWidget(self.combo_cond_op, 3, 4)

        self.spin_cond_val = QSpinBox()
        self.spin_cond_val.setRange(0, 90)
        self.spin_cond_val.setValue(9)
        grid_form.addWidget(self.spin_cond_val, 3, 5)

        # Parametri simulazione
        grid_form.addWidget(QLabel("Colpi di Gioco:"), 4, 0)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 24)
        self.spin_colpi.setValue(9)
        grid_form.addWidget(self.spin_colpi, 4, 1)

        grid_form.addWidget(QLabel("Scansione Ultime:"), 4, 2)
        self.spin_ultime = QSpinBox()
        self.spin_ultime.setRange(10, 10000)
        self.spin_ultime.setValue(100)
        grid_form.addWidget(self.spin_ultime, 4, 3)

        # Pulsanti
        btn_layout = QHBoxLayout()
        self.btn_backtest = QPushButton("Lancia Simulazione Storica (Backtest)")
        self.btn_backtest.setStyleSheet("background-color: #e65100; color: white; font-weight: bold; padding: 6px 14px;")
        self.btn_backtest.clicked.connect(self.esegui_backtest)
        btn_layout.addWidget(self.btn_backtest)

        self.btn_esporta = QPushButton("Esporta Report CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        btn_layout.addWidget(self.btn_esporta)

        grid_form.addLayout(btn_layout, 4, 4, 1, 2)
        layout.addWidget(box_form)

        # Riquadro KPI Metriche Aggregate
        self.box_kpi = QGroupBox("Metriche di Rendimento Storico (KPI)")
        layout_kpi = QHBoxLayout(self.box_kpi)

        self.kpi_casi = self._crea_card_kpi("Casi Trovati", "0")
        self.kpi_vinti = self._crea_card_kpi("Casi Positivi", "0")
        self.kpi_percentuale = self._crea_card_kpi("% Successo", "0.0%")
        self.kpi_colpo_medio = self._crea_card_kpi("Colpo Medio", "0.0")
        self.kpi_streak = self._crea_card_kpi("Max Streak V / P", "0 / 0")

        layout_kpi.addWidget(self.kpi_casi)
        layout_kpi.addWidget(self.kpi_vinti)
        layout_kpi.addWidget(self.kpi_percentuale)
        layout_kpi.addWidget(self.kpi_colpo_medio)
        layout_kpi.addWidget(self.kpi_streak)
        layout.addWidget(self.box_kpi)

        # Tabella Dettagli Casi
        self.tabella = QTableWidget()
        self.tabella.setColumnCount(8)
        self.tabella.setHorizontalHeaderLabels([
            "Concorso", "Data", "Ruote Gioco", "Ambata", "Abbinamenti", "Esito", "Colpo", "Dettaglio Sortita"
        ])
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella.setAlternatingRowColors(True)
        layout.addWidget(self.tabella)

        # Barra di stato
        self.lbl_stato = QLabel("Pronto per il backtest delle formule.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def _crea_card_kpi(self, titolo: str, valore_iniziale: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("background-color: #21212a; border-radius: 6px; padding: 4px;")
        ly = QVBoxLayout(card)
        ly.setContentsMargins(6, 4, 6, 4)
        ly.setSpacing(2)

        lbl_t = QLabel(titolo)
        lbl_t.setStyleSheet("color: #9e9e9e; font-size: 10px; font-weight: bold;")
        lbl_v = QLabel(valore_iniziale)
        lbl_v.setStyleSheet("color: #00e676; font-size: 16px; font-weight: bold;")
        lbl_v.setObjectName("valore")

        ly.addWidget(lbl_t, alignment=Qt.AlignmentFlag.AlignCenter)
        ly.addWidget(lbl_v, alignment=Qt.AlignmentFlag.AlignCenter)
        return card

    def _aggiorna_card_kpi(self, card: QFrame, val_str: str, colore: str = "#00e676"):
        lbl = card.findChild(QLabel, "valore")
        if lbl:
            lbl.setText(val_str)
            lbl.setStyleSheet(f"color: {colore}; font-size: 16px; font-weight: bold;")

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = BacktestEngine(archivio)
        self.lbl_stato.setText(f"Archivio pronto con {len(archivio)} concorsi.")

    def _on_preset_selected(self, idx: int):
        if idx > 0:
            txt = self.sender().currentText().replace("°", "")
            self.txt_ambata.setText(txt)

    def _on_cond_tipo_changed(self, idx: int):
        attiva = (idx > 0)
        self.combo_cond_r1.setEnabled(attiva)
        self.spin_cond_pos1.setEnabled(attiva)
        self.combo_cond_op.setEnabled(attiva)
        self.spin_cond_val.setEnabled(attiva)

    def esegui_backtest(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        nome = self.txt_nome.text().strip() or "Regola Senza Nome"
        expr_ambata = self.txt_ambata.text().strip()
        if not expr_ambata:
            QMessageBox.warning(self, "Attenzione", "Inserire la formula per l'ambata.")
            return

        ruote_gioco = self.combo_ruota_gioco.currentData()
        usa_vert = self.chk_vertibile.isChecked()
        usa_diam = self.chk_diametrale.isChecked()

        raw_abbinamenti = [x.strip() for x in self.txt_abbinamenti.text().split(",") if x.strip()]

        # Condizione
        tipo_cond = self.combo_cond_tipo.currentText().lower()
        if "nessuna" in tipo_cond:
            cond = CondizioneRegola(tipo="nessuna")
        else:
            chiave_tipo = "figura" if "figura" in tipo_cond else ("cadenza" if "cadenza" in tipo_cond else ("decina" if "decina" in tipo_cond else ("parita" if "parit" in tipo_cond else "distanza")))
            cond = CondizioneRegola(
                tipo=chiave_tipo,
                ruota_1=self.combo_cond_r1.currentData(),
                pos_1=self.spin_cond_pos1.value(),
                operatore=self.combo_cond_op.currentText(),
                valore_atteso=self.spin_cond_val.value()
            )

        regola = RegolaSommativa(
            nome=nome,
            expr_ambata=expr_ambata,
            ruote_gioco=ruote_gioco,
            condizione=cond,
            expr_abbinamenti=raw_abbinamenti,
            usa_vertibile=usa_vert,
            usa_diametrale=usa_diam
        )

        colpi = self.spin_colpi.value()
        ultime = self.spin_ultime.value()
        start_idx = max(0, len(self.archivio) - ultime)

        self.btn_backtest.setEnabled(False)
        self.lbl_stato.setText("Simulazione backtest in corso...")

        try:
            report = self.engine.esegui_backtest_regola(
                regola=regola,
                colpi=colpi,
                start_idx=start_idx
            )
            self.ultimo_report = report
            self._visualizza_report(report)
            self.lbl_stato.setText(f"Backtest completato: {report.totale_casi} casi elaborati.")
        finally:
            self.btn_backtest.setEnabled(True)

    def _visualizza_report(self, rep: ReportBacktest):
        # Aggiorna KPI
        self._aggiorna_card_kpi(self.kpi_casi, str(rep.totale_casi), "#ffffff")
        self._aggiorna_card_kpi(self.kpi_vinti, str(rep.casi_positivi), "#00e676")
        colore_pct = "#00e676" if rep.percentuale_successo >= 65 else ("#ffeb3b" if rep.percentuale_successo >= 45 else "#ff5252")
        self._aggiorna_card_kpi(self.kpi_percentuale, f"{rep.percentuale_successo:.1f}%", colore_pct)
        self._aggiorna_card_kpi(self.kpi_colpo_medio, f"{rep.colpo_medio:.1f}", "#29b6f6")
        self._aggiorna_card_kpi(self.kpi_streak, f"+{rep.max_streak_positivi} / -{rep.max_streak_negativi}", "#ab47bc")

        font_bold = self.font()
        font_bold.setBold(True)

        # Popola Tabella Casi
        self.tabella.setRowCount(len(rep.casi))
        for row, c in enumerate(reversed(rep.casi)):
            self.tabella.setItem(row, 0, QTableWidgetItem(str(c.id_concorso)))
            self.tabella.setItem(row, 1, QTableWidgetItem(c.data.strftime("%d/%m/%Y")))
            self.tabella.setItem(row, 2, QTableWidgetItem(", ".join(c.ruote_gioco)))

            item_amb = QTableWidgetItem(f"{c.ambata:02d}")
            item_amb.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_amb.setFont(font_bold)
            item_amb.setForeground(Qt.GlobalColor.cyan)
            self.tabella.setItem(row, 3, item_amb)

            self.tabella.setItem(row, 4, QTableWidgetItem(", ".join(f"{a:02d}" for a in c.abbinamenti)))

            item_es = QTableWidgetItem(c.esito.tipo_sortita)
            item_es.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c.esito.positivo:
                item_es.setForeground(Qt.GlobalColor.green)
            elif c.esito.tipo_sortita == "Negativo":
                item_es.setForeground(Qt.GlobalColor.red)
            self.tabella.setItem(row, 5, item_es)

            colpo_txt = f"{c.esito.colpo}°" if c.esito.colpo else "-"
            item_c = QTableWidgetItem(colpo_txt)
            item_c.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 6, item_c)

            det_txt = ""
            if c.esito.positivo:
                det_txt = f"Ruota {c.esito.ruota_esito}: {', '.join(str(n) for n in c.esito.numeri_usciti)}"
            self.tabella.setItem(row, 7, QTableWidgetItem(det_txt))

    def esporta_csv(self):
        if not self.ultimo_report:
            QMessageBox.information(self, "Esporta", "Nessun report di backtest da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Esporta Report Backtest", "report_backtest.csv", "File CSV (*.csv)")
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# Report Backtest: {self.ultimo_report.nome_regola}\n")
                f.write(f"# Casi Totali: {self.ultimo_report.totale_casi} | Positivi: {self.ultimo_report.casi_positivi} | WinRate: {self.ultimo_report.percentuale_successo}%\n")
                f.write("Concorso;Data;Ruote;Ambata;Abbinamenti;Esito;Colpo;RuotaEsito;NumeriUsciti\n")
                for c in self.ultimo_report.casi:
                    abb_str = " ".join(str(a) for a in c.abbinamenti)
                    r_es = c.esito.ruota_esito or ""
                    num_usc = " ".join(str(n) for n in c.esito.numeri_usciti)
                    colp_s = str(c.esito.colpo) if c.esito.colpo else ""
                    f.write(f"{c.id_concorso};{c.data.strftime('%Y-%m-%d')};{'-'.join(c.ruote_gioco)};{c.ambata};{abb_str};{c.esito.tipo_sortita};{colp_s};{r_es};{num_usc}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")
