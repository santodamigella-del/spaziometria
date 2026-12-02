"""
ui/tab_tecnica_spie.py
Scheda specializzata per la Tecnica Avanzata sui Numeri Spia basata su
Frequenza, Ciclometria e Intelligenza Artificiale (Pattern Anomali / Z-Score).
Include selezione da 5 a 10 numeri, resoconto analitico, quadro estrazionale
colorato (Verde: Spia, Blu: Numeri consigliati più presenti, Rosso: Altri estratti)
e Validazione a 2 Tempi (Tempo 1: Ricerca Previsione, Tempo 2: Verifica Attendibilità).
"""

from typing import Optional, List, Tuple
from datetime import date
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox, QFrame, QCheckBox,
    QLineEdit, QColor, QFont, QDateEdit, QDate, QScrollArea, QSplitter
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.spy_technique import (
    TecnicaSpieIAEngine, RisultatoTecnicaSpieIA, RisultatoVerifica2Tempi
)
from .widget_cerchio import CerchioCiclometricoWidget


class TabTecnicaSpie(QWidget):
    """
    Scheda per la tecnica avanzata su spie con colorazione archivio (Verde/Blu/Rosso),
    ranking ibrido Frequenza + Ciclometria + Pattern Anomali IA e
    calcolo a 2 Tempi per la verifica dell'attendibilità reale della previsione.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[TecnicaSpieIAEngine] = None
        self.ultimo_risultato: Optional[RisultatoTecnicaSpieIA] = None
        self.ultimo_risultato_2tempi: Optional[RisultatoVerifica2Tempi] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # ── 1. Pannello di Configurazione Parametri ───────────────────────────
        box_form = QGroupBox("⚙️ Parametri Tecnica Spie & Calcolo a 2 Tempi (Ricerca & Verifica Attendibilità)")
        grid_form = QGridLayout(box_form)
        grid_form.setContentsMargins(8, 8, 8, 8)
        grid_form.setHorizontalSpacing(10)
        grid_form.setVerticalSpacing(6)

        # Riga 0: Parametri Base Gioco
        grid_form.addWidget(QLabel("Numero Spia (1-90):"), 0, 0)
        self.spin_spia = QSpinBox()
        self.spin_spia.setRange(1, 90)
        self.spin_spia.setValue(90)
        grid_form.addWidget(self.spin_spia, 0, 1)

        grid_form.addWidget(QLabel("Ruota Spia:"), 0, 2)
        self.combo_ruota_spia = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota_spia.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_ruota_spia, 0, 3)

        grid_form.addWidget(QLabel("Ruota/e di Gioco:"), 0, 4)
        self.combo_ruote_gioco = QComboBox()
        self.combo_ruote_gioco.addItem("Stessa Ruota della Spia", "STESSA")
        self.combo_ruote_gioco.addItem("TUTTE LE RUOTE (11 Ruote incl. Nazionale)", "ALL")
        for r in RUOTE_STANDARD:
            self.combo_ruote_gioco.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_ruote_gioco, 0, 5)

        grid_form.addWidget(QLabel("Colpi:"), 0, 6)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 24)
        self.spin_colpi.setValue(9)
        grid_form.addWidget(self.spin_colpi, 0, 7)

        grid_form.addWidget(QLabel("Numeri (5..10):"), 0, 8)
        self.spin_k_numeri = QSpinBox()
        self.spin_k_numeri.setRange(5, 10)
        self.spin_k_numeri.setValue(5)
        self.spin_k_numeri.setPrefix("Top ")
        grid_form.addWidget(self.spin_k_numeri, 0, 9)

        # Riga 1: Box a 2 Tempi (Studio T1 & Verifica T2)
        box_tempi = QGroupBox("🗓️ Periodi di Calcolo a 2 Tempi")
        box_tempi.setStyleSheet("QGroupBox { font-weight: bold; color: #80cbc4; }")
        ly_tempi = QHBoxLayout(box_tempi)
        ly_tempi.setContentsMargins(6, 4, 6, 4)
        ly_tempi.setSpacing(12)

        # Tempo 1: Studio / Ricerca Previsione
        box_t1 = QFrame()
        box_t1.setStyleSheet("background-color: #1a2228; border-radius: 4px; padding: 3px;")
        ly_t1 = QHBoxLayout(box_t1)
        ly_t1.setContentsMargins(4, 2, 4, 2)
        ly_t1.addWidget(QLabel("<b>1° TEMPO (Ricerca/Studio):</b>"))
        ly_t1.addWidget(QLabel("Da:"))
        self.date_inizio_t1 = QDateEdit()
        self.date_inizio_t1.setCalendarPopup(True)
        self.date_inizio_t1.setDate(QDate(2015, 1, 1))
        self.date_inizio_t1.setDisplayFormat("dd/MM/yyyy")
        ly_t1.addWidget(self.date_inizio_t1)

        ly_t1.addWidget(QLabel("A:"))
        self.date_fine_t1 = QDateEdit()
        self.date_fine_t1.setCalendarPopup(True)
        self.date_fine_t1.setDate(QDate(2024, 12, 31))
        self.date_fine_t1.setDisplayFormat("dd/MM/yyyy")
        ly_t1.addWidget(self.date_fine_t1)
        ly_tempi.addWidget(box_t1, stretch=1)

        # Tempo 2: Verifica Attendibilità
        box_t2 = QFrame()
        box_t2.setStyleSheet("background-color: #231c28; border-radius: 4px; padding: 3px;")
        ly_t2 = QHBoxLayout(box_t2)
        ly_t2.setContentsMargins(4, 2, 4, 2)
        self.chk_abilita_t2 = QCheckBox("<b>2° TEMPO (Verifica Attendibilità):</b>")
        self.chk_abilita_t2.setChecked(True)
        ly_t2.addWidget(self.chk_abilita_t2)

        ly_t2.addWidget(QLabel("Da:"))
        self.date_inizio_t2 = QDateEdit()
        self.date_inizio_t2.setCalendarPopup(True)
        self.date_inizio_t2.setDate(QDate(2025, 1, 1))
        self.date_inizio_t2.setDisplayFormat("dd/MM/yyyy")
        ly_t2.addWidget(self.date_inizio_t2)

        ly_t2.addWidget(QLabel("A:"))
        self.date_fine_t2 = QDateEdit()
        self.date_fine_t2.setCalendarPopup(True)
        self.date_fine_t2.setDate(QDate(2026, 12, 31))
        self.date_fine_t2.setDisplayFormat("dd/MM/yyyy")
        ly_t2.addWidget(self.date_fine_t2)
        ly_tempi.addWidget(box_t2, stretch=1)

        grid_form.addWidget(box_tempi, 1, 0, 1, 10)

        # Riga 2: Pulsanti di Azione
        btn_layout = QHBoxLayout()
        self.btn_elabora_2tempi = QPushButton("🔬 Calcola & Verifica Attendibilità (2 Tempi)")
        self.btn_elabora_2tempi.setStyleSheet(
            "background-color: #00897b; color: white; font-weight: bold; font-size: 13px; padding: 6px 14px; border-radius: 4px;"
        )
        self.btn_elabora_2tempi.clicked.connect(self.esegui_tecnica_2tempi)
        btn_layout.addWidget(self.btn_elabora_2tempi)

        self.btn_elabora_solo_t1 = QPushButton("🚀 Elabora Solo 1° Tempo (Studio)")
        self.btn_elabora_solo_t1.setStyleSheet(
            "background-color: #37474f; color: white; padding: 6px 12px; border-radius: 4px;"
        )
        self.btn_elabora_solo_t1.clicked.connect(self.esegui_tecnica_solo_studio)
        btn_layout.addWidget(self.btn_elabora_solo_t1)

        self.btn_mostra_cerchio = QPushButton("⭕ Mostra sul Cerchio")
        self.btn_mostra_cerchio.clicked.connect(self._mostra_su_cerchio)
        btn_layout.addWidget(self.btn_mostra_cerchio)

        self.btn_esporta = QPushButton("💾 Esporta Resoconto CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        btn_layout.addWidget(self.btn_esporta)

        grid_form.addLayout(btn_layout, 2, 0, 1, 10)
        layout.addWidget(box_form)

        # ── 2. Riquadro KPI Metriche Rapide ──────────────────────────────────
        box_kpi = QGroupBox("Resoconto Globale / Tempo 1")
        ly_kpi = QHBoxLayout(box_kpi)
        ly_kpi.setContentsMargins(6, 4, 6, 4)

        self.kpi_casi = self._crea_card("Casi Rilevati", "0")
        self.kpi_vinti = self._crea_card("Casi Vincenti", "0")
        self.kpi_winrate = self._crea_card("Percentuale Esito", "0.0%")
        self.kpi_ambate_ambi = self._crea_card("Ambi / Terni Vinti", "0 / 0")
        self.kpi_colpo_medio = self._crea_card("Colpo Medio", "0.0")

        ly_kpi.addWidget(self.kpi_casi)
        ly_kpi.addWidget(self.kpi_vinti)
        ly_kpi.addWidget(self.kpi_winrate)
        ly_kpi.addWidget(self.kpi_ambate_ambi)
        ly_kpi.addWidget(self.kpi_colpo_medio)
        layout.addWidget(box_kpi)

        # ── 3. Schede dei Risultati Dettagliati ───────────────────────────────
        self.tabs = QTabWidget()

        # Tab A: Pronostico Ibrido (I 5-10 Numeri Consigliati)
        self.tabella_pronostico = QTableWidget()
        self.tabella_pronostico.setColumnCount(8)
        self.tabella_pronostico.setHorizontalHeaderLabels([
            "Ranking", "Numero", "Score Totale", "Score Frequenza",
            "Score Ciclometria", "Pattern Anomalo IA (Z-Score)", "Presenze T1", "Relazione con la Spia"
        ])
        self.tabella_pronostico.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_pronostico.setAlternatingRowColors(True)
        self.tabs.addTab(self.tabella_pronostico, "🎯 Numeri Consigliati (Top 5-10)")

        # Tab B: Verifica Attendibilità a 2 Tempi
        self.tab_verifica_2tempi = self._crea_tab_verifica_2tempi()
        self.tabs.addTab(self.tab_verifica_2tempi, "🔬 Verifica Attendibilità (2 Tempi)")

        # Tab C: Quadro Estrazionale Colorato (VERDE: Spia, BLU: Consigliati usciti, ROSSO: Altri)
        pannello_quadro = QWidget()
        v_quadro = QVBoxLayout(pannello_quadro)
        v_quadro.setContentsMargins(6, 6, 6, 6)
        v_quadro.setSpacing(6)

        # Barra superiore quadro con filtri e legenda
        h_filtro_quadro = QHBoxLayout()
        self.combo_vista_quadro = QComboBox()
        self.combo_vista_quadro.addItems([
            "Visualizza Tutti i Casi (Studio + Verifica)",
            "Visualizza Solo Casi 1° Tempo (Studio)",
            "Visualizza Solo Casi 2° Tempo (Verifica)"
        ])
        self.combo_vista_quadro.currentIndexChanged.connect(self._filtra_vista_quadro)
        h_filtro_quadro.addWidget(QLabel("<b>Vista Quadro:</b>"))
        h_filtro_quadro.addWidget(self.combo_vista_quadro)
        h_filtro_quadro.addStretch()

        lbl_legenda = QLabel(
            "<b>LEGENDA:</b> &nbsp;&nbsp;"
            "<span style='color: #00e676; font-weight: bold;'>🟩 VERDE = Spia</span> &nbsp;|&nbsp; "
            "<span style='color: #00d2ff; font-weight: bold;'>🟦 BLU = Numeri Consigliati Usciti</span> &nbsp;|&nbsp; "
            "<span style='color: #ff5252; font-weight: bold;'>🟥 ROSSO = Altri Estratti Neutri</span>"
        )
        lbl_legenda.setStyleSheet("background-color: #1a1a24; padding: 4px 8px; border-radius: 4px; border: 1px solid #333344;")
        h_filtro_quadro.addWidget(lbl_legenda)
        v_quadro.addLayout(h_filtro_quadro)

        self.tabella_quadro = QTableWidget()
        self.tabella_quadro.setColumnCount(9)
        self.tabella_quadro.setHorizontalHeaderLabels([
            "Concorso", "Data", "Ruota", "Fase / Colpo", "1° Estratto", "2° Estratto", "3° Estratto", "4° Estratto", "5° Estratto"
        ])
        self.tabella_quadro.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_quadro.setAlternatingRowColors(True)
        v_quadro.addWidget(self.tabella_quadro)

        self.tabs.addTab(pannello_quadro, "🎨 Quadro Archivio Colorato (Verde / Blu / Rosso)")

        # Tab D: Dettaglio Concorsi ed Esiti
        self.tabella_casi = QTableWidget()
        self.tabella_casi.setColumnCount(8)
        self.tabella_casi.setHorizontalHeaderLabels([
            "Tempo", "Concorso Spia", "Data Spia", "Ruota", "Esito Finale", "Colpo Sortita", "Ruota Sortita", "Numeri Vincenti Usciti"
        ])
        self.tabella_casi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_casi.setAlternatingRowColors(True)
        self.tabs.addTab(self.tabella_casi, "📋 Resoconto Casi Storici")

        layout.addWidget(self.tabs, stretch=1)

        # Barra di stato
        self.lbl_stato = QLabel("Pronto per l'elaborazione della tecnica su spie a 2 Tempi.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def _crea_tab_verifica_2tempi(self) -> QWidget:
        """Crea il pannello dedicato al test di attendibilità nel 2° Tempo (mai tagliato)."""
        widget = QWidget()
        ly = QVBoxLayout(widget)
        ly.setContentsMargins(6, 6, 6, 6)
        ly.setSpacing(6)

        # 1. Banner Giudizio Attendibilità
        self.banner_giudizio = QLabel("In attesa di elaborazione a 2 Tempi...")
        self.banner_giudizio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.banner_giudizio.setStyleSheet(
            "background-color: #263238; color: #b0bec5; font-size: 13px; font-weight: bold; "
            "padding: 8px; border-radius: 5px; border: 1px solid #37474f;"
        )
        ly.addWidget(self.banner_giudizio)

        # 2. Riquadro KPI a Confronto Diretto: Tempo 1 (Studio) vs Tempo 2 (Verifica)
        box_confronto_kpi = QGroupBox("📊 Confronto Prestazioni: 1° Tempo (Studio) vs 2° Tempo (Verifica Attendibilità Fuori Campione)")
        box_confronto_kpi.setStyleSheet("QGroupBox { font-weight: bold; color: #90caf9; }")
        ly_ckpi = QHBoxLayout(box_confronto_kpi)
        ly_ckpi.setContentsMargins(6, 4, 6, 4)
        ly_ckpi.setSpacing(8)

        # Colonna T1
        self.kpi_t1_casi = self._crea_card("T1 Casi Studio", "0")
        self.kpi_t1_win = self._crea_card("T1 WinRate Studio", "0.0%")
        self.kpi_t1_colpo = self._crea_card("T1 Colpo Medio", "0.0")

        # Colonna T2
        self.kpi_t2_casi = self._crea_card("T2 Casi Verifica", "0")
        self.kpi_t2_win = self._crea_card("T2 Attendibilità Reale", "0.0%")
        self.kpi_t2_colpo = self._crea_card("T2 Colpo Medio", "0.0")
        self.kpi_t2_vincite = self._crea_card("T2 Ambi / Terni", "0 / 0")

        ly_ckpi.addWidget(self.kpi_t1_casi)
        ly_ckpi.addWidget(self.kpi_t1_win)
        ly_ckpi.addWidget(self.kpi_t1_colpo)
        ly_ckpi.addWidget(self.kpi_t2_casi)
        ly_ckpi.addWidget(self.kpi_t2_win)
        ly_ckpi.addWidget(self.kpi_t2_colpo)
        ly_ckpi.addWidget(self.kpi_t2_vincite)
        ly.addWidget(box_confronto_kpi)

        # 3. Tabella dei Casi avvenuti nel Tempo 2 (Verifica Reale)
        lbl_tbl_t2 = QLabel("<b>Dettaglio Occorrenze Spia nel 2° Tempo (Verifica Reale Fuori Campione):</b>")
        lbl_tbl_t2.setStyleSheet("color: #ce93d8; font-size: 11px;")
        ly.addWidget(lbl_tbl_t2)

        self.tabella_t2_casi = QTableWidget()
        self.tabella_t2_casi.setColumnCount(7)
        self.tabella_t2_casi.setHorizontalHeaderLabels([
            "Concorso Spia", "Data Spia", "Ruota", "Esito Attendibilità", "Colpo Sortita", "Ruota Esito", "Numeri Vincenti Usciti"
        ])
        self.tabella_t2_casi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_t2_casi.setAlternatingRowColors(True)
        ly.addWidget(self.tabella_t2_casi, stretch=1)

        return widget

    def _crea_card(self, titolo: str, val_iniziale: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("background-color: #21212a; border-radius: 6px; padding: 4px;")
        ly = QVBoxLayout(card)
        ly.setContentsMargins(6, 4, 6, 4)
        ly.setSpacing(2)

        lbl_t = QLabel(titolo)
        lbl_t.setStyleSheet("color: #9e9e9e; font-size: 10px; font-weight: bold;")
        lbl_v = QLabel(val_iniziale)
        lbl_v.setStyleSheet("color: #00d2ff; font-size: 15px; font-weight: bold;")
        lbl_v.setObjectName("valore")

        ly.addWidget(lbl_t, alignment=Qt.AlignmentFlag.AlignCenter)
        ly.addWidget(lbl_v, alignment=Qt.AlignmentFlag.AlignCenter)
        return card

    def _aggiorna_card(self, card: QFrame, val_str: str, colore: str = "#00d2ff"):
        lbl = card.findChild(QLabel, "valore")
        if lbl:
            lbl.setText(val_str)
            lbl.setStyleSheet(f"color: {colore}; font-size: 15px; font-weight: bold;")

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = TecnicaSpieIAEngine(archivio)
        tot = len(archivio)
        self.lbl_stato.setText(f"Archivio pronto con {tot} estrazioni storiche.")

        # Se l'archivio ha estrazioni, aggiorna le date in modo coerente
        if tot > 0:
            d_ini = archivio[0].data
            d_fin = archivio[-1].data
            # Se l'archivio inizia prima del 2015 o dopo, regoliamo i QDateEdit
            if d_ini.year <= 2015:
                self.date_inizio_t1.setDate(QDate(2015, 1, 1))
            else:
                self.date_inizio_t1.setDate(QDate(d_ini.year, d_ini.month, d_ini.day))

            if d_fin.year >= 2026:
                self.date_fine_t2.setDate(QDate(d_fin.year, d_fin.month, d_fin.day))
            elif d_fin.year >= 2025:
                self.date_fine_t2.setDate(QDate(d_fin.year, d_fin.month, d_fin.day))
            else:
                # Piccolo archivio di esempio: dividi a metà (70% studio, 30% verifica)
                split_idx = max(1, int(tot * 0.70))
                d_split = archivio[split_idx].data
                self.date_inizio_t1.setDate(QDate(d_ini.year, d_ini.month, d_ini.day))
                self.date_fine_t1.setDate(QDate(d_split.year, d_split.month, d_split.day))
                self.date_inizio_t2.setDate(QDate(d_split.year, d_split.month, d_split.day))
                self.date_fine_t2.setDate(QDate(d_fin.year, d_fin.month, d_fin.day))

    @staticmethod
    def _qdate_to_date(qd: QDate) -> date:
        return date(qd.year(), qd.month(), qd.day())

    # ── Elaborazione 2 Tempi (Studio + Verifica Attendibilità) ─────────────────
    def esegui_tecnica_2tempi(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        spia = self.spin_spia.value()
        r_spia = self.combo_ruota_spia.currentData()
        r_gioco_mode = self.combo_ruote_gioco.currentData()
        colpi = self.spin_colpi.value()
        k_num = self.spin_k_numeri.value()

        if r_gioco_mode == "STESSA":
            ruote_gioco = [r_spia]
        elif r_gioco_mode == "ALL":
            ruote_gioco = RUOTE_STANDARD.copy()
        else:
            ruote_gioco = [r_gioco_mode]

        d_ini_t1 = self._qdate_to_date(self.date_inizio_t1.date())
        d_fin_t1 = self._qdate_to_date(self.date_fine_t1.date())
        d_ini_t2 = self._qdate_to_date(self.date_inizio_t2.date())
        d_fin_t2 = self._qdate_to_date(self.date_fine_t2.date())

        if d_fin_t1 < d_ini_t1:
            QMessageBox.warning(self, "Date T1 non valide", "Nel 1° Tempo (Studio) la data fine deve essere >= data inizio.")
            return

        if self.chk_abilita_t2.isChecked() and d_fin_t2 < d_ini_t2:
            QMessageBox.warning(self, "Date T2 non valide", "Nel 2° Tempo (Verifica) la data fine deve essere >= data inizio.")
            return

        self.btn_elabora_2tempi.setEnabled(False)
        self.btn_elabora_solo_t1.setEnabled(False)
        self.lbl_stato.setText("Elaborazione tecnica a 2 Tempi (Studio & Verifica Attendibilità) in corso...")

        try:
            res_2t = self.engine.elabora_tecnica_due_tempi(
                numero_spia=spia,
                ruota_spia=r_spia,
                ruote_gioco=ruote_gioco,
                periodo_studio=(d_ini_t1, d_fin_t1),
                periodo_verifica=(d_ini_t2, d_fin_t2),
                colpi=colpi,
                k_numeri=k_num
            )
            self.ultimo_risultato_2tempi = res_2t
            self.ultimo_risultato = res_2t.risultato_studio_t1
            self._visualizza_risultati_2tempi(res_2t)
            self.tabs.setCurrentWidget(self.tab_verifica_2tempi)
            self.lbl_stato.setText(
                f"Calcolo 2 Tempi completato su Spia {spia} ({r_spia}) | "
                f"Studio: {res_2t.risultato_studio_t1.totale_casi} casi | "
                f"Verifica: {res_2t.totale_casi_t2} casi | Attendibilità: {res_2t.percentuale_attendibilita_t2}%"
            )
        except Exception as e:
            QMessageBox.critical(self, "Errore 2 Tempi", f"Si è verificato un errore:\n{str(e)}")
        finally:
            self.btn_elabora_2tempi.setEnabled(True)
            self.btn_elabora_solo_t1.setEnabled(True)

    # ── Elaborazione Singolo Tempo (Solo Studio) ──────────────────────────────
    def esegui_tecnica(self):
        """Alias di retrocompatibilità."""
        return self.esegui_tecnica_solo_studio()

    def esegui_tecnica_solo_studio(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        spia = self.spin_spia.value()
        r_spia = self.combo_ruota_spia.currentData()
        r_gioco_mode = self.combo_ruote_gioco.currentData()
        colpi = self.spin_colpi.value()
        k_num = self.spin_k_numeri.value()

        if r_gioco_mode == "STESSA":
            ruote_gioco = [r_spia]
        elif r_gioco_mode == "ALL":
            ruote_gioco = RUOTE_STANDARD.copy()
        else:
            ruote_gioco = [r_gioco_mode]

        d_ini_t1 = self._qdate_to_date(self.date_inizio_t1.date())
        d_fin_t1 = self._qdate_to_date(self.date_fine_t1.date())

        if d_fin_t1 < d_ini_t1:
            QMessageBox.warning(self, "Date non valide", "La data fine deve essere >= data inizio.")
            return

        self.btn_elabora_2tempi.setEnabled(False)
        self.btn_elabora_solo_t1.setEnabled(False)
        self.lbl_stato.setText("Elaborazione tecnica su 1° Tempo (Studio)...")

        try:
            res_studio = self.engine.elabora_tecnica(
                numero_spia=spia,
                ruota_spia=r_spia,
                ruote_gioco=ruote_gioco,
                data_inizio=d_ini_t1,
                data_fine=d_fin_t1,
                colpi=colpi,
                k_numeri=k_num
            )
            self.ultimo_risultato = res_studio
            self.ultimo_risultato_2tempi = None
            self._visualizza_risultati(res_studio)
            self.tabs.setCurrentIndex(0)
            self.banner_giudizio.setText("È stato elaborato solo il 1° Tempo (Studio). Clicca su 'Calcola & Verifica Attendibilità' per il test a 2 Tempi.")
            self.banner_giudizio.setStyleSheet(
                "background-color: #263238; color: #ffb74d; font-size: 13px; font-weight: bold; padding: 8px; border-radius: 5px;"
            )
            self.lbl_stato.setText(
                f"Studio completato su Spia {spia} ({r_spia}): {res_studio.totale_casi} casi trovati | Top {k_num} numeri."
            )
        except Exception as e:
            QMessageBox.critical(self, "Errore Studio", str(e))
        finally:
            self.btn_elabora_2tempi.setEnabled(True)
            self.btn_elabora_solo_t1.setEnabled(True)

    # ── Popolamento Risultati ─────────────────────────────────────────────────
    def _visualizza_risultati_2tempi(self, res_2t: RisultatoVerifica2Tempi):
        res_t1 = res_2t.risultato_studio_t1

        # 1. Aggiorna KPI Studio Principali
        self._visualizza_risultati(res_t1)

        # 2. Aggiorna Banner Giudizio
        bg_col = "#1b5e20" if res_2t.percentuale_attendibilita_t2 >= 65 else ("#e65100" if res_2t.percentuale_attendibilita_t2 >= 45 else "#b71c1c")
        if res_2t.totale_casi_t2 == 0:
            bg_col = "#37474f"
        self.banner_giudizio.setText(
            f"VERIFICA ATTENDIBILITÀ 2° TEMPO: {res_2t.giudizio_attendibilita}\n"
            f"Previsione ricavata nel 1° Tempo ({res_2t.periodo_studio[0].strftime('%d/%m/%Y')} – {res_2t.periodo_studio[1].strftime('%d/%m/%Y')}) "
            f"→ Testata nel 2° Tempo ({res_2t.periodo_verifica[0].strftime('%d/%m/%Y')} – {res_2t.periodo_verifica[1].strftime('%d/%m/%Y')})"
        )
        self.banner_giudizio.setStyleSheet(
            f"background-color: {bg_col}; color: #ffffff; font-size: 13px; font-weight: bold; padding: 8px; border-radius: 5px;"
        )

        # 3. Aggiorna KPI Confronto 2 Tempi
        self._aggiorna_card(self.kpi_t1_casi, str(res_t1.totale_casi), "#ffffff")
        self._aggiorna_card(self.kpi_t1_win, f"{res_t1.percentuale_successo:.1f}%", "#00e676" if res_t1.percentuale_successo >= 65 else "#ffb74d")
        self._aggiorna_card(self.kpi_t1_colpo, f"{res_t1.colpo_medio:.1f}°", "#29b6f6")

        self._aggiorna_card(self.kpi_t2_casi, str(res_2t.totale_casi_t2), "#ffffff")
        col_win_t2 = "#00e676" if res_2t.percentuale_attendibilita_t2 >= 65 else ("#ffb74d" if res_2t.percentuale_attendibilita_t2 >= 45 else "#ff5252")
        self._aggiorna_card(self.kpi_t2_win, f"{res_2t.percentuale_attendibilita_t2:.1f}%", col_win_t2)
        self._aggiorna_card(self.kpi_t2_colpo, f"{res_2t.colpo_medio_t2:.1f}°", "#29b6f6")
        self._aggiorna_card(self.kpi_t2_vincite, f"{res_2t.vincite_ambo_t2} Ambi / {res_2t.vincite_terno_t2} Terni", "#ce93d8")

        # 4. Popola Tabella Casi T2 (Verifica Attendibilità)
        self.tabella_t2_casi.setRowCount(len(res_2t.casi_t2))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, c in enumerate(reversed(res_2t.casi_t2)):
            self.tabella_t2_casi.setItem(row, 0, QTableWidgetItem(str(c.id_concorso)))
            self.tabella_t2_casi.setItem(row, 1, QTableWidgetItem(c.data_spia.strftime("%d/%m/%Y")))
            self.tabella_t2_casi.setItem(row, 2, QTableWidgetItem(c.ruota_spia))

            item_esito = QTableWidgetItem(c.esito.tipo_sortita)
            item_esito.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c.esito.positivo:
                item_esito.setForeground(QColor("#00e676"))
                item_esito.setFont(font_bold)
            elif c.esito.tipo_sortita == "Negativo":
                item_esito.setForeground(QColor("#ff5252"))
            else:
                item_esito.setForeground(QColor("#ffb74d"))
            self.tabella_t2_casi.setItem(row, 3, item_esito)

            colp_str = f"{c.esito.colpo}° colpo" if c.esito.colpo else "-"
            item_colp = QTableWidgetItem(colp_str)
            item_colp.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_t2_casi.setItem(row, 4, item_colp)

            self.tabella_t2_casi.setItem(row, 5, QTableWidgetItem(c.esito.ruota_esito or "-"))

            presi_str = "  ".join(f"{x:02d}" for x in c.esito.numeri_usciti) if c.esito.numeri_usciti else "-"
            item_presi = QTableWidgetItem(presi_str)
            item_presi.setFont(font_bold)
            item_presi.setForeground(QColor("#00d2ff") if c.esito.positivo else QColor("#9e9e9e"))
            self.tabella_t2_casi.setItem(row, 6, item_presi)

        # 5. Popola Tabella Casi Storici con colonna Tempo
        tutti_i_casi = [("T1 (Studio)", c) for c in res_t1.casi] + [("T2 (Verifica)", c) for c in res_2t.casi_t2]
        self.tabella_casi.setRowCount(len(tutti_i_casi))
        for row, (label_t, c) in enumerate(reversed(tutti_i_casi)):
            item_t = QTableWidgetItem(label_t)
            item_t.setFont(font_bold)
            item_t.setForeground(QColor("#80cbc4") if "T1" in label_t else QColor("#ce93d8"))
            self.tabella_casi.setItem(row, 0, item_t)
            self.tabella_casi.setItem(row, 1, QTableWidgetItem(str(c.id_concorso)))
            self.tabella_casi.setItem(row, 2, QTableWidgetItem(c.data_spia.strftime("%d/%m/%Y")))
            self.tabella_casi.setItem(row, 3, QTableWidgetItem(c.ruota_spia))

            item_esito = QTableWidgetItem(c.esito.tipo_sortita)
            item_esito.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c.esito.positivo:
                item_esito.setForeground(QColor("#00e676"))
                item_esito.setFont(font_bold)
            elif c.esito.tipo_sortita == "Negativo":
                item_esito.setForeground(QColor("#ff5252"))
            self.tabella_casi.setItem(row, 4, item_esito)

            colp_str = f"{c.esito.colpo}°" if c.esito.colpo else "-"
            self.tabella_casi.setItem(row, 5, QTableWidgetItem(colp_str))
            self.tabella_casi.setItem(row, 6, QTableWidgetItem(c.esito.ruota_esito or "-"))
            presi_str = " ".join(f"{x:02d}" for x in c.esito.numeri_usciti) if c.esito.numeri_usciti else "-"
            self.tabella_casi.setItem(row, 7, QTableWidgetItem(presi_str))

        # 6. Aggiorna Quadro Colorato
        self._filtra_vista_quadro()

    def _visualizza_risultati(self, res: RisultatoTecnicaSpieIA):
        # 1. Aggiorna KPI
        self._aggiorna_card(self.kpi_casi, str(res.totale_casi), "#ffffff")
        self._aggiorna_card(self.kpi_vinti, str(res.casi_positivi), "#00e676")
        colore_pct = "#00e676" if res.percentuale_successo >= 65 else ("#ffeb3b" if res.percentuale_successo >= 45 else "#ff5252")
        self._aggiorna_card(self.kpi_winrate, f"{res.percentuale_successo:.1f}%", colore_pct)
        self._aggiorna_card(self.kpi_ambate_ambi, f"{res.vincite_ambo} Ambi / {res.vincite_terno} Terni", "#00d2ff")
        self._aggiorna_card(self.kpi_colpo_medio, f"{res.colpo_medio:.1f}° colpo", "#29b6f6")

        # 2. Popola Tabella Pronostico (I 5-10 Numeri Consigliati)
        self.tabella_pronostico.setRowCount(len(res.numeri_consigliati))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, n_det in enumerate(res.numeri_consigliati):
            item_rank = QTableWidgetItem(f"{row + 1}°")
            item_rank.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 0, item_rank)

            item_n = QTableWidgetItem(f"{n_det.numero:02d}")
            item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_n.setFont(font_bold)
            item_n.setForeground(QColor("#00d2ff"))
            self.tabella_pronostico.setItem(row, 1, item_n)

            item_tot = QTableWidgetItem(f"{n_det.score_totale:.1f}")
            item_tot.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_tot.setFont(font_bold)
            item_tot.setForeground(QColor("#00e676"))
            self.tabella_pronostico.setItem(row, 2, item_tot)

            self.tabella_pronostico.setItem(row, 3, QTableWidgetItem(f"{n_det.score_frequenza:.1f}"))
            self.tabella_pronostico.setItem(row, 4, QTableWidgetItem(f"{n_det.score_ciclometria:.1f}"))

            item_ia = QTableWidgetItem(f"{n_det.score_ia_anomalia:.1f} (Z={n_det.z_score_anomalia:+.2f})")
            item_ia.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 5, item_ia)

            item_p = QTableWidgetItem(f"{n_det.presenze} ({n_det.casi_positivi} casi)")
            item_p.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 6, item_p)

            item_rel = QTableWidgetItem(n_det.relazione_ciclometrica)
            self.tabella_pronostico.setItem(row, 7, item_rel)

        # 3. Popola Quadro Colorato se non già in modalità 2 tempi
        if not self.ultimo_risultato_2tempi:
            self._popola_quadro_colorato(res.casi, res.numero_spia, {x.numero for x in res.numeri_consigliati})

            # Popola Tabella Casi Storici
            self.tabella_casi.setRowCount(len(res.casi))
            for row, c in enumerate(reversed(res.casi)):
                self.tabella_casi.setItem(row, 0, QTableWidgetItem("T1 (Studio)"))
                self.tabella_casi.setItem(row, 1, QTableWidgetItem(str(c.id_concorso)))
                self.tabella_casi.setItem(row, 2, QTableWidgetItem(c.data_spia.strftime("%d/%m/%Y")))
                self.tabella_casi.setItem(row, 3, QTableWidgetItem(c.ruota_spia))

                item_esito = QTableWidgetItem(c.esito.tipo_sortita)
                item_esito.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if c.esito.positivo:
                    item_esito.setForeground(QColor("#00e676"))
                    item_esito.setFont(font_bold)
                elif c.esito.tipo_sortita == "Negativo":
                    item_esito.setForeground(QColor("#ff5252"))
                self.tabella_casi.setItem(row, 4, item_esito)

                colp_str = f"{c.esito.colpo}°" if c.esito.colpo else "-"
                self.tabella_casi.setItem(row, 5, QTableWidgetItem(colp_str))
                self.tabella_casi.setItem(row, 6, QTableWidgetItem(c.esito.ruota_esito or "-"))
                presi_str = " ".join(f"{x:02d}" for x in c.esito.numeri_usciti) if c.esito.numeri_usciti else "-"
                self.tabella_casi.setItem(row, 7, QTableWidgetItem(presi_str))

    def _filtra_vista_quadro(self):
        """Filtra il quadro colorato a seconda della selezione (Tutti, Solo T1 o Solo T2)."""
        if not self.ultimo_risultato:
            return

        set_consigliati = {x.numero for x in self.ultimo_risultato.numeri_consigliati}
        spia_val = self.ultimo_risultato.numero_spia

        if self.ultimo_risultato_2tempi:
            idx = self.combo_vista_quadro.currentIndex()
            if idx == 1:
                casi_da_mostrare = self.ultimo_risultato_2tempi.risultato_studio_t1.casi
            elif idx == 2:
                casi_da_mostrare = self.ultimo_risultato_2tempi.casi_t2
            else:
                casi_da_mostrare = self.ultimo_risultato_2tempi.risultato_studio_t1.casi + self.ultimo_risultato_2tempi.casi_t2
        else:
            casi_da_mostrare = self.ultimo_risultato.casi

        self._popola_quadro_colorato(casi_da_mostrare, spia_val, set_consigliati)

    def _popola_quadro_colorato(self, casi: list, spia_val: int, set_consigliati: set):
        tot_righe = sum(1 + len(c.estrazioni_colpi) for c in casi)
        self.tabella_quadro.setRowCount(tot_righe)

        current_row = 0
        font_bold = self.font()
        font_bold.setBold(True)

        color_spia = QColor("#00e676")       # VERDE
        color_top = QColor("#00d2ff")        # BLU / CIANO
        color_altri = QColor("#ff5252")      # ROSSO

        for caso in reversed(casi):
            est_spia = self.archivio.get_by_concorso(caso.id_concorso)
            nums_spia_ruota = est_spia.get_numeri(caso.ruota_spia) if est_spia else ()

            self.tabella_quadro.setItem(current_row, 0, QTableWidgetItem(str(caso.id_concorso)))
            self.tabella_quadro.setItem(current_row, 1, QTableWidgetItem(caso.data_spia.strftime("%d/%m/%Y")))
            self.tabella_quadro.setItem(current_row, 2, QTableWidgetItem(caso.ruota_spia))

            item_fase = QTableWidgetItem("🎯 EVENTO SPIA")
            item_fase.setFont(font_bold)
            item_fase.setForeground(color_spia)
            self.tabella_quadro.setItem(current_row, 3, item_fase)

            for p in range(5):
                val_n = nums_spia_ruota[p] if len(nums_spia_ruota) > p else 0
                item_num = QTableWidgetItem(f"{val_n:02d}" if val_n > 0 else "-")
                item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_num.setFont(font_bold)

                if val_n == spia_val:
                    item_num.setForeground(color_spia)
                    item_num.setBackground(QColor(0, 230, 118, 55))
                elif val_n in set_consigliati:
                    item_num.setForeground(color_top)
                else:
                    item_num.setForeground(color_altri)

                self.tabella_quadro.setItem(current_row, 4 + p, item_num)

            current_row += 1

            for colpo_num, conc_sub, d_sub, r_sub, nums_usciti in caso.estrazioni_colpi:
                self.tabella_quadro.setItem(current_row, 0, QTableWidgetItem(str(conc_sub)))
                self.tabella_quadro.setItem(current_row, 1, QTableWidgetItem(d_sub.strftime("%d/%m/%Y")))
                self.tabella_quadro.setItem(current_row, 2, QTableWidgetItem(r_sub))

                item_colpo = QTableWidgetItem(f"Colpo {colpo_num}°")
                self.tabella_quadro.setItem(current_row, 3, item_colpo)

                for p in range(5):
                    val_n = nums_usciti[p] if len(nums_usciti) > p else 0
                    item_num = QTableWidgetItem(f"{val_n:02d}" if val_n > 0 else "-")
                    item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                    if val_n == spia_val:
                        item_num.setForeground(color_spia)
                        item_num.setFont(font_bold)
                    elif val_n in set_consigliati:
                        item_num.setForeground(color_top)
                        item_num.setFont(font_bold)
                        item_num.setBackground(QColor(0, 210, 255, 45))
                    else:
                        item_num.setForeground(color_altri)

                    self.tabella_quadro.setItem(current_row, 4 + p, item_num)

                current_row += 1

    def _mostra_su_cerchio(self):
        """Disegna i 5-10 numeri consigliati e la spia sul cerchio ciclometrico."""
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Attenzione", "Elaborare prima la tecnica per visualizzare la geometria.")
            return

        parent_win = self.window()
        if hasattr(parent_win, "tab_spaziometria") and parent_win.tab_spaziometria:
            vertici = [x.numero for x in self.ultimo_risultato.numeri_consigliati]
            parent_win.tab_spaziometria.cerchio.imposta_figura(
                vertici=vertici,
                chiusure=[self.ultimo_risultato.numero_spia],
                titolo=f"Tecnica Spia {self.ultimo_risultato.numero_spia} ({self.ultimo_risultato.ruota_spia}) - Top {self.ultimo_risultato.k_numeri} Numeri"
            )
            if hasattr(parent_win, "tabs"):
                parent_win.tabs.setCurrentWidget(parent_win.tab_spaziometria)

    def esporta_csv(self):
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Esporta", "Nessuna tecnica elaborata da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta Resoconto Tecnica Spie",
            f"resoconto_tecnica_spia_{self.ultimo_risultato.numero_spia}.csv",
            "File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# Resoconto Tecnica Spia: Numero {self.ultimo_risultato.numero_spia} su {self.ultimo_risultato.ruota_spia}\n")
                f.write(f"# Numeri in gioco: {', '.join(str(x.numero) for x in self.ultimo_risultato.numeri_consigliati)}\n")
                if self.ultimo_risultato_2tempi:
                    f.write(f"# ANALISI A 2 TEMPI: {self.ultimo_risultato_2tempi.giudizio_attendibilita}\n")
                    f.write(f"# Tempo 1 (Studio): {self.ultimo_risultato_2tempi.periodo_studio[0]} -> {self.ultimo_risultato_2tempi.periodo_studio[1]} | Win: {self.ultimo_risultato.percentuale_successo}%\n")
                    f.write(f"# Tempo 2 (Verifica): {self.ultimo_risultato_2tempi.periodo_verifica[0]} -> {self.ultimo_risultato_2tempi.periodo_verifica[1]} | Attendibilita: {self.ultimo_risultato_2tempi.percentuale_attendibilita_t2}%\n")
                f.write("Tempo;ConcorsoSpia;DataSpia;RuotaSpia;Esito;ColpoSortita;RuotaSortita;NumeriUsciti\n")
                
                casi_list = []
                if self.ultimo_risultato_2tempi:
                    casi_list.extend([("T1", c) for c in self.ultimo_risultato_2tempi.risultato_studio_t1.casi])
                    casi_list.extend([("T2", c) for c in self.ultimo_risultato_2tempi.casi_t2])
                else:
                    casi_list.extend([("T1", c) for c in self.ultimo_risultato.casi])

                for tag, c in casi_list:
                    c_colp = str(c.esito.colpo) if c.esito.colpo else ""
                    c_presi = " ".join(str(n) for n in c.esito.numeri_usciti)
                    f.write(f"{tag};{c.id_concorso};{c.data_spia.strftime('%Y-%m-%d')};{c.ruota_spia};{c.esito.tipo_sortita};{c_colp};{c.esito.ruota_esito or ''};{c_presi}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")

    def _visualizza_risultati(self, res: RisultatoTecnicaSpieIA):
        # 1. Aggiorna KPI
        self._aggiorna_card(self.kpi_casi, str(res.totale_casi), "#ffffff")
        self._aggiorna_card(self.kpi_vinti, str(res.casi_positivi), "#00e676")
        colore_pct = "#00e676" if res.percentuale_successo >= 65 else ("#ffeb3b" if res.percentuale_successo >= 45 else "#ff5252")
        self._aggiorna_card(self.kpi_winrate, f"{res.percentuale_successo:.1f}%", colore_pct)
        self._aggiorna_card(self.kpi_ambate_ambi, f"{res.vincite_ambo} Ambi / {res.vincite_terno} Terni", "#00d2ff")
        self._aggiorna_card(self.kpi_colpo_medio, f"{res.colpo_medio:.1f}° colpo", "#29b6f6")

        # 2. Popola Tabella Pronostico (I 5-10 Numeri Consigliati)
        self.tabella_pronostico.setRowCount(len(res.numeri_consigliati))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, n_det in enumerate(res.numeri_consigliati):
            item_rank = QTableWidgetItem(f"{row + 1}°")
            item_rank.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 0, item_rank)

            item_n = QTableWidgetItem(f"{n_det.numero:02d}")
            item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_n.setFont(font_bold)
            item_n.setForeground(QColor("#00d2ff"))
            self.tabella_pronostico.setItem(row, 1, item_n)

            item_tot = QTableWidgetItem(f"{n_det.score_totale:.1f}")
            item_tot.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_tot.setFont(font_bold)
            item_tot.setForeground(QColor("#00e676"))
            self.tabella_pronostico.setItem(row, 2, item_tot)

            self.tabella_pronostico.setItem(row, 3, QTableWidgetItem(f"{n_det.score_frequenza:.1f}"))
            self.tabella_pronostico.setItem(row, 4, QTableWidgetItem(f"{n_det.score_ciclometria:.1f}"))

            item_ia = QTableWidgetItem(f"{n_det.score_ia_anomalia:.1f} (Z={n_det.z_score_anomalia:+.2f})")
            item_ia.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 5, item_ia)

            item_p = QTableWidgetItem(f"{n_det.presenze} ({n_det.casi_positivi} casi)")
            item_p.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_pronostico.setItem(row, 6, item_p)

            item_rel = QTableWidgetItem(n_det.relazione_ciclometrica)
            self.tabella_pronostico.setItem(row, 7, item_rel)

        # 3. Popola Quadro Estrazionale Colorato (VERDE: Spia, BLU: Consigliati usciti, ROSSO: Altri)
        set_consigliati = {x.numero for x in res.numeri_consigliati}
        spia_val = res.numero_spia

        # Conta righe necessarie nel quadro
        tot_righe_quadro = 0
        for c in res.casi:
            tot_righe_quadro += 1 + len(c.estrazioni_colpi)

        self.tabella_quadro.setRowCount(tot_righe_quadro)
        current_row = 0

        color_spia = QColor("#00e676")       # VERDE
        color_top = QColor("#00d2ff")        # BLU / CIANO
        color_altri = QColor("#ff5252")      # ROSSO

        for caso in reversed(res.casi):
            # Riga Evento Spia
            est_spia = self.archivio.get_by_concorso(caso.id_concorso)
            nums_spia_ruota = est_spia.get_numeri(caso.ruota_spia) if est_spia else ()

            self.tabella_quadro.setItem(current_row, 0, QTableWidgetItem(str(caso.id_concorso)))
            self.tabella_quadro.setItem(current_row, 1, QTableWidgetItem(caso.data_spia.strftime("%d/%m/%Y")))
            self.tabella_quadro.setItem(current_row, 2, QTableWidgetItem(caso.ruota_spia))

            item_fase = QTableWidgetItem("🎯 EVENTO SPIA")
            item_fase.setFont(font_bold)
            item_fase.setForeground(color_spia)
            self.tabella_quadro.setItem(current_row, 3, item_fase)

            for p in range(5):
                val_n = nums_spia_ruota[p] if len(nums_spia_ruota) > p else 0
                item_num = QTableWidgetItem(f"{val_n:02d}" if val_n > 0 else "-")
                item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_num.setFont(font_bold)

                if val_n == spia_val:
                    item_num.setForeground(color_spia)
                    item_num.setBackground(QColor(0, 230, 118, 50))
                elif val_n in set_consigliati:
                    item_num.setForeground(color_top)
                else:
                    item_num.setForeground(color_altri)

                self.tabella_quadro.setItem(current_row, 4 + p, item_num)

            current_row += 1

            # Righe Colpi Successivi
            for colpo_num, conc_sub, d_sub, r_sub, nums_usciti in caso.estrazioni_colpi:
                self.tabella_quadro.setItem(current_row, 0, QTableWidgetItem(str(conc_sub)))
                self.tabella_quadro.setItem(current_row, 1, QTableWidgetItem(d_sub.strftime("%d/%m/%Y")))
                self.tabella_quadro.setItem(current_row, 2, QTableWidgetItem(r_sub))

                item_colpo = QTableWidgetItem(f"Colpo {colpo_num}°")
                self.tabella_quadro.setItem(current_row, 3, item_colpo)

                for p in range(5):
                    val_n = nums_usciti[p] if len(nums_usciti) > p else 0
                    item_num = QTableWidgetItem(f"{val_n:02d}" if val_n > 0 else "-")
                    item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                    if val_n == spia_val:
                        item_num.setForeground(color_spia)
                        item_num.setFont(font_bold)
                    elif val_n in set_consigliati:
                        item_num.setForeground(color_top)
                        item_num.setFont(font_bold)
                        item_num.setBackground(QColor(0, 210, 255, 45))
                    else:
                        item_num.setForeground(color_altri)

                    self.tabella_quadro.setItem(current_row, 4 + p, item_num)

                current_row += 1

        # 4. Popola Tabella Casi Storici
        self.tabella_casi.setRowCount(len(res.casi))
        for row, c in enumerate(reversed(res.casi)):
            self.tabella_casi.setItem(row, 0, QTableWidgetItem(str(c.id_concorso)))
            self.tabella_casi.setItem(row, 1, QTableWidgetItem(c.data_spia.strftime("%d/%m/%Y")))
            self.tabella_casi.setItem(row, 2, QTableWidgetItem(c.ruota_spia))

            item_esito = QTableWidgetItem(c.esito.tipo_sortita)
            item_esito.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c.esito.positivo:
                item_esito.setForeground(Qt.GlobalColor.green)
                item_esito.setFont(font_bold)
            elif c.esito.tipo_sortita == "Negativo":
                item_esito.setForeground(Qt.GlobalColor.red)
            self.tabella_casi.setItem(row, 3, item_esito)

            colp_str = f"{c.esito.colpo}°" if c.esito.colpo else "-"
            self.tabella_casi.setItem(row, 4, QTableWidgetItem(colp_str))
            self.tabella_casi.setItem(row, 5, QTableWidgetItem(c.esito.ruota_esito or "-"))

            presi_str = " ".join(f"{x:02d}" for x in c.esito.numeri_usciti) if c.esito.numeri_usciti else "-"
            self.tabella_casi.setItem(row, 6, QTableWidgetItem(presi_str))

    def _mostra_su_cerchio(self):
        """Disegna i 5-10 numeri consigliati e la spia sul cerchio ciclometrico."""
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Attenzione", "Elaborare prima la tecnica per visualizzare la geometria.")
            return

        parent_win = self.window()
        if hasattr(parent_win, "tab_spaziometria") and parent_win.tab_spaziometria:
            vertici = [x.numero for x in self.ultimo_risultato.numeri_consigliati]
            parent_win.tab_spaziometria.cerchio.imposta_figura(
                vertici=vertici,
                chiusure=[self.ultimo_risultato.numero_spia],
                titolo=f"Tecnica Spia {self.ultimo_risultato.numero_spia} ({self.ultimo_risultato.ruota_spia}) - Top {self.ultimo_risultato.k_numeri} Numeri"
            )
            # Passa alla scheda spaziometria
            if hasattr(parent_win, "tabs"):
                parent_win.tabs.setCurrentWidget(parent_win.tab_spaziometria)

    def esporta_csv(self):
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Esporta", "Nessuna tecnica elaborata da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta Resoconto Tecnica Spie",
            f"resoconto_tecnica_spia_{self.ultimo_risultato.numero_spia}.csv",
            "File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# Resoconto Tecnica Spia: Numero {self.ultimo_risultato.numero_spia} su {self.ultimo_risultato.ruota_spia}\n")
                f.write(f"# Numeri in gioco: {', '.join(str(x.numero) for x in self.ultimo_risultato.numeri_consigliati)}\n")
                f.write(f"# Casi Totali: {self.ultimo_risultato.totale_casi} | Vinti: {self.ultimo_risultato.casi_positivi} | WinRate: {self.ultimo_risultato.percentuale_successo}%\n")
                f.write("ConcorsoSpia;DataSpia;RuotaSpia;Esito;ColpoSortita;RuotaSortita;NumeriUsciti\n")
                for c in self.ultimo_risultato.casi:
                    c_colp = str(c.esito.colpo) if c.esito.colpo else ""
                    c_presi = " ".join(str(n) for n in c.esito.numeri_usciti)
                    f.write(f"{c.id_concorso};{c.data_spia.strftime('%Y-%m-%d')};{c.ruota_spia};{c.esito.tipo_sortita};{c_colp};{c.esito.ruota_esito or ''};{c_presi}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")
