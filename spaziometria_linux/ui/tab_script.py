"""
ui/tab_script.py
Scheda Grafica 'Script & Tecniche Lotto' (SpazioScript Linux),
ispirata alla funzione Script di Spaziometria (LuigiB) ma orientata a tecniche complete
con tutte le regole del gioco del Lotto, poste economiche e resoconti di verifica.
"""

from datetime import date
from typing import Optional
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox,
    QFrame, QCheckBox, QDateEdit, QDate, QSplitter, QPlainTextEdit,
    QTextEdit, QColor, QFont
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.script_engine import (
    ScriptEngine, RisultatoScriptTecnica, SCRIPT_PREDEFINITI
)


class TabScriptTecniche(QWidget):
    """
    Scheda per scrivere, caricare ed eseguire Tecniche e Script del Lotto
    con impostazione regole di gioco, poste in euro e resoconti storici di verifica.
    """

    FUNZIONI_AIUTO = [
        ("Estratto(i, \"BA\", 1)", "Legge il 1° estratto di Bari all'estrazione i"),
        ("Posizione(i, \"BA\", 90)", "Restituisce la posizione (1..5) del 90 o 0 se assente"),
        ("Fuori90(n)", "Normalizza un numero con la regola del Fuori 90"),
        ("Distanza(a, b)", "Distanza ciclometrica minima (0..45)"),
        ("Vertibile(n)", "Restituisce il vertibile del numero"),
        ("Diametrale(n)", "Numero a distanza ciclometrica 45"),
        ("Figura(n) / Cadenza(n)", "Calcola figura (1..9) o cadenza (0..9)"),
        ("RitardoEstratto(n, \"BA\", i)", "Ritardo del numero n su BA all'indice i"),
        ("ImpostaGiocata(1, [n1, n2], [\"BA\"], colpi=ColpiDefault)", "Imposta la giocata su ruote e colpi"),
        ("Gioca(i)", "Esegue e verifica la giocata dall'estrazione i"),
        ("Scrivi(\"testo\")", "Stampa una riga nel log del resoconto"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[ScriptEngine] = None
        self.ultimo_risultato: Optional[RisultatoScriptTecnica] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── 1. Pannello Configurazione Tecnica & Regole del Lotto ─────────────
        box_ctrl = QGroupBox("📜 Configurazione Tecnica / Script & Regole del Gioco del Lotto")
        grid_c = QGridLayout(box_ctrl)
        grid_c.setContentsMargins(8, 6, 8, 6)
        grid_c.setHorizontalSpacing(10)
        grid_c.setVerticalSpacing(6)

        # Riga 0: Selezione Tecnica Precaricata e File
        grid_c.addWidget(QLabel("<b>Tecnica / Script:</b>"), 0, 0)
        self.combo_preset = QComboBox()
        for nome in SCRIPT_PREDEFINITI.keys():
            self.combo_preset.addItem(nome)
        self.combo_preset.currentIndexChanged.connect(self._carica_preset)
        grid_c.addWidget(self.combo_preset, 0, 1, 1, 3)

        h_file = QHBoxLayout()
        self.btn_apri_script = QPushButton("📂 Apri Script...")
        self.btn_apri_script.clicked.connect(self._apri_script_da_file)
        h_file.addWidget(self.btn_apri_script)

        self.btn_salva_script = QPushButton("💾 Salva Script...")
        self.btn_salva_script.clicked.connect(self._salva_script_su_file)
        h_file.addWidget(self.btn_salva_script)
        grid_c.addLayout(h_file, 0, 4, 1, 2)

        # Date di Analisi
        grid_c.addWidget(QLabel("<b>Da Data:</b>"), 0, 6)
        self.date_inizio = QDateEdit()
        self.date_inizio.setCalendarPopup(True)
        self.date_inizio.setDate(QDate(2016, 1, 1))
        self.date_inizio.setDisplayFormat("dd/MM/yyyy")
        grid_c.addWidget(self.date_inizio, 0, 7)

        grid_c.addWidget(QLabel("<b>A Data:</b>"), 0, 8)
        self.date_fine = QDateEdit()
        self.date_fine.setCalendarPopup(True)
        self.date_fine.setDate(QDate(2026, 12, 31))
        self.date_fine.setDisplayFormat("dd/MM/yyyy")
        grid_c.addWidget(self.date_fine, 0, 9)

        # Riga 1: Regole Lotto (Ruota Default, Colpi, Interruzione, Poste €)
        grid_c.addWidget(QLabel("<b>Ruota Default:</b>"), 1, 0)
        self.combo_ruota_def = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota_def.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        self.combo_ruota_def.addItem("TUTTE LE RUOTE (11 Ruote)", "ALL")
        grid_c.addWidget(self.combo_ruota_def, 1, 1)

        grid_c.addWidget(QLabel("<b>Colpi:</b>"), 1, 2)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 24)
        self.spin_colpi.setValue(9)
        grid_c.addWidget(self.spin_colpi, 1, 3)

        self.chk_interrompi = QCheckBox("Interrompi al 1° Esito")
        self.chk_interrompi.setChecked(True)
        grid_c.addWidget(self.chk_interrompi, 1, 4, 1, 2)

        # Poste in Euro
        h_poste = QHBoxLayout()
        h_poste.addWidget(QLabel("<b>Poste €:</b> Estr."))
        self.spin_posta_est = QDoubleSpinBox()
        self.spin_posta_est.setRange(0.0, 100.0)
        self.spin_posta_est.setSingleStep(0.5)
        self.spin_posta_est.setValue(1.0)
        h_poste.addWidget(self.spin_posta_est)

        h_poste.addWidget(QLabel("Ambo"))
        self.spin_posta_ambo = QDoubleSpinBox()
        self.spin_posta_ambo.setRange(0.0, 100.0)
        self.spin_posta_ambo.setSingleStep(0.5)
        self.spin_posta_ambo.setValue(1.0)
        h_poste.addWidget(self.spin_posta_ambo)

        h_poste.addWidget(QLabel("Terno"))
        self.spin_posta_terno = QDoubleSpinBox()
        self.spin_posta_terno.setRange(0.0, 100.0)
        self.spin_posta_terno.setSingleStep(0.5)
        self.spin_posta_terno.setValue(0.0)
        h_poste.addWidget(self.spin_posta_terno)
        grid_c.addLayout(h_poste, 1, 6, 1, 4)

        # Riga 2: Pulsanti di Esecuzione
        h_btn = QHBoxLayout()
        self.btn_esegui = QPushButton("▶️ Esegui Tecnica / Script e Verifica Esiti")
        self.btn_esegui.setStyleSheet(
            "background-color: #00897b; color: white; font-weight: bold; font-size: 13px; padding: 6px 14px; border-radius: 4px;"
        )
        self.btn_esegui.clicked.connect(self.esegui_script)
        h_btn.addWidget(self.btn_esegui)

        self.btn_cerchio = QPushButton("⭕ Ultima Previsione sul Cerchio")
        self.btn_cerchio.clicked.connect(self._mostra_su_cerchio)
        h_btn.addWidget(self.btn_cerchio)

        self.btn_esporta = QPushButton("💾 Esporta Resoconto CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        h_btn.addWidget(self.btn_esporta)

        grid_c.addLayout(h_btn, 2, 0, 1, 10)
        layout.addWidget(box_ctrl)

        # ── 2. Splitter Centrale: Editor Script (SX) + Resoconto Verifica (DX) ──
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Pannello Sinistro: Editor Codice + Assistente Funzioni
        widget_sx = QWidget()
        v_sx = QVBoxLayout(widget_sx)
        v_sx.setContentsMargins(0, 0, 0, 0)
        v_sx.setSpacing(4)

        v_sx.addWidget(QLabel("<b>Editor Tecnica / SpazioScript (Python):</b>"))
        self.editor_codice = QPlainTextEdit()
        font_code = QFont("Monospace", 10)
        font_code.setStyleHint(QFont.StyleHint.TypeWriter)
        self.editor_codice.setFont(font_code)
        self.editor_codice.setStyleSheet(
            "background-color: #14141d; color: #e0f2f1; border: 1px solid #2d2d3a; padding: 6px;"
        )
        v_sx.addWidget(self.editor_codice, stretch=1)

        # Barra inserimento rapido funzioni Lotto
        h_help = QHBoxLayout()
        h_help.addWidget(QLabel("<b>Inserisci Funzione:</b>"))
        self.combo_funzioni = QComboBox()
        for f_sig, f_desc in self.FUNZIONI_AIUTO:
            self.combo_funzioni.addItem(f"{f_sig}  —  {f_desc}", f_sig)
        h_help.addWidget(self.combo_funzioni, stretch=1)

        btn_inserisci = QPushButton("➕ Inserisci")
        btn_inserisci.clicked.connect(self._inserisci_funzione)
        h_help.addWidget(btn_inserisci)
        v_sx.addLayout(h_help)

        splitter.addWidget(widget_sx)

        # Pannello Destro: KPI + Schede Resoconto
        widget_dx = QWidget()
        v_dx = QVBoxLayout(widget_dx)
        v_dx.setContentsMargins(0, 0, 0, 0)
        v_dx.setSpacing(6)

        # Card KPI
        box_kpi = QGroupBox("Resoconto Statistico & Economico Tecnica")
        ly_kpi = QHBoxLayout(box_kpi)
        ly_kpi.setContentsMargins(6, 4, 6, 4)

        self.kpi_casi = self._crea_card("Casi Giocati", "0")
        self.kpi_vinti = self._crea_card("Casi Vincenti", "0")
        self.kpi_winrate = self._crea_card("Esito %", "0.0%")
        self.kpi_colpo = self._crea_card("Colpo Medio", "0.0°")
        self.kpi_sorti = self._crea_card("Estr / Ambi / Terni", "0 / 0 / 0")
        self.kpi_utile = self._crea_card("Utile / ROI", "0.00 €")

        ly_kpi.addWidget(self.kpi_casi)
        ly_kpi.addWidget(self.kpi_vinti)
        ly_kpi.addWidget(self.kpi_winrate)
        ly_kpi.addWidget(self.kpi_colpo)
        ly_kpi.addWidget(self.kpi_sorti)
        ly_kpi.addWidget(self.kpi_utile)
        v_dx.addWidget(box_kpi)

        # Tab Risultati
        self.tabs_res = QTabWidget()

        # Tab 1: Tabella Casi & Esiti
        self.tabella_casi = QTableWidget()
        self.tabella_casi.setColumnCount(9)
        self.tabella_casi.setHorizontalHeaderLabels([
            "Caso", "Concorso", "Data", "Ruote", "Numeri", "Esito", "Colpo", "Dettaglio Vincite", "Utile €"
        ])
        self.tabella_casi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_casi.setAlternatingRowColors(True)
        self.tabs_res.addTab(self.tabella_casi, "📋 Resoconto Casi & Esiti")

        # Tab 2: Log / Output Testuale SpazioScript
        self.txt_output = QTextEdit()
        self.txt_output.setReadOnly(True)
        self.txt_output.setFont(font_code)
        self.txt_output.setStyleSheet("background-color: #14141d; color: #b2ebf2;")
        self.tabs_res.addTab(self.txt_output, "📝 Output & Log Tecnica")

        v_dx.addWidget(self.tabs_res, stretch=1)
        splitter.addWidget(widget_dx)

        splitter.setStretchFactor(0, 42)
        splitter.setStretchFactor(1, 58)
        layout.addWidget(splitter, stretch=1)

        # Barra di stato
        self.lbl_stato = QLabel("Pronto. Scegli una tecnica preimpostata o scrivi il tuo script Lotto.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

        # Carica il primo preset all'avvio
        self._carica_preset()

    def _crea_card(self, titolo: str, val_iniziale: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("background-color: #21212a; border-radius: 6px; padding: 4px;")
        ly = QVBoxLayout(card)
        ly.setContentsMargins(4, 3, 4, 3)
        ly.setSpacing(2)

        lbl_t = QLabel(titolo)
        lbl_t.setStyleSheet("color: #9e9e9e; font-size: 10px; font-weight: bold;")
        lbl_v = QLabel(val_iniziale)
        lbl_v.setStyleSheet("color: #00d2ff; font-size: 13px; font-weight: bold;")
        lbl_v.setObjectName("valore")

        ly.addWidget(lbl_t, alignment=Qt.AlignmentFlag.AlignCenter)
        ly.addWidget(lbl_v, alignment=Qt.AlignmentFlag.AlignCenter)
        return card

    def _aggiorna_card(self, card: QFrame, val_str: str, colore: str = "#00d2ff"):
        lbl = card.findChild(QLabel, "valore")
        if lbl:
            lbl.setText(val_str)
            lbl.setStyleSheet(f"color: {colore}; font-size: 13px; font-weight: bold;")

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = ScriptEngine(archivio)
        tot = len(archivio)
        if tot > 0:
            d_ini = archivio[0].data
            d_fin = archivio[-1].data
            self.date_inizio.setDate(QDate(d_ini.year, d_ini.month, d_ini.day))
            self.date_fine.setDate(QDate(d_fin.year, d_fin.month, d_fin.day))
        self.lbl_stato.setText(f"Archivio pronto con {tot} estrazioni storiche per esecuzione script.")

    def _carica_preset(self):
        nome = self.combo_preset.currentText()
        if nome in SCRIPT_PREDEFINITI:
            self.editor_codice.setPlainText(SCRIPT_PREDEFINITI[nome])

    def _inserisci_funzione(self):
        sig = self.combo_funzioni.currentData()
        if sig:
            self.editor_codice.insertPlainText(sig)
            self.editor_codice.setFocus()

    def _apri_script_da_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Apri Script Tecnica", "", "Script Python (*.py *.txt);;Tutti (*.*)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                self.editor_codice.setPlainText(f.read())
            self.lbl_stato.setText(f"Script caricato da: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore Apertura", str(e))

    def _salva_script_su_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Salva Script Tecnica", "mia_tecnica_lotto.py", "Script Python (*.py)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.editor_codice.toPlainText())
            QMessageBox.information(self, "Salvataggio Riuscito", f"Script salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore Salvataggio", str(e))

    @staticmethod
    def _qdate_to_date(qd: QDate) -> date:
        return date(qd.year(), qd.month(), qd.day())

    def esegui_script(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        codice = self.editor_codice.toPlainText()
        d_ini = self._qdate_to_date(self.date_inizio.date())
        d_fin = self._qdate_to_date(self.date_fine.date())
        colpi = self.spin_colpi.value()
        interrompi = self.chk_interrompi.isChecked()

        r_sel = self.combo_ruota_def.currentData()
        ruote_def = list(RUOTE_STANDARD) if r_sel == "ALL" else [r_sel]

        poste = {
            1: self.spin_posta_est.value(),
            2: self.spin_posta_ambo.value(),
            3: self.spin_posta_terno.value(),
            4: 0.0
        }

        self.btn_esegui.setEnabled(False)
        self.lbl_stato.setText("Esecuzione tecnica / script sull'archivio in corso...")

        try:
            ris = self.engine.esegui_script(
                codice_script=codice,
                data_inizio=d_ini,
                data_fine=d_fin,
                ruote_default=ruote_def,
                colpi_default=colpi,
                interrompi_primo_esito=interrompi,
                poste=poste
            )
            self.ultimo_risultato = ris
            self._visualizza_risultato(ris)
        finally:
            self.btn_esegui.setEnabled(True)

    def _visualizza_risultato(self, ris: RisultatoScriptTecnica):
        if not ris.successo:
            self.txt_output.setPlainText(f"❌ ERRORE DI ESECUZIONE:\n\n{ris.errore_msg}")
            self.tabs_res.setCurrentIndex(1)
            self.lbl_stato.setText("Errore nello script. Controlla il pannello Output & Log.")
            return

        # 1. Aggiorna Card KPI
        self._aggiorna_card(self.kpi_casi, str(ris.totale_casi), "#ffffff")
        self._aggiorna_card(self.kpi_vinti, str(ris.casi_positivi), "#00e676")
        col_pct = "#00e676" if ris.percentuale_esito >= 65 else ("#ffb74d" if ris.percentuale_esito >= 45 else "#ff5252")
        self._aggiorna_card(self.kpi_winrate, f"{ris.percentuale_esito:.1f}%", col_pct)
        self._aggiorna_card(self.kpi_colpo, f"{ris.colpo_medio:.1f}°", "#29b6f6")
        self._aggiorna_card(self.kpi_sorti, f"{ris.totale_estratti} / {ris.totale_ambi} / {ris.totale_terni}", "#ce93d8")

        col_ut = "#00e676" if ris.utile_netto >= 0 else "#ff5252"
        self._aggiorna_card(self.kpi_utile, f"{ris.utile_netto:+.2f}€ ({ris.roi_percentuale:+.1f}%)", col_ut)

        # 2. Popola Tabella Casi
        self.tabella_casi.setRowCount(len(ris.casi))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, c in enumerate(reversed(ris.casi)):
            self.tabella_casi.setItem(row, 0, QTableWidgetItem(f"#{c.numero_caso}"))
            self.tabella_casi.setItem(row, 1, QTableWidgetItem(str(c.id_concorso)))
            self.tabella_casi.setItem(row, 2, QTableWidgetItem(c.data_previsione.strftime("%d/%m/%Y")))
            self.tabella_casi.setItem(row, 3, QTableWidgetItem(",".join(c.ruote)))

            nums_str = " ".join(f"{n:02d}" for n in c.numeri)
            item_n = QTableWidgetItem(nums_str)
            item_n.setFont(font_bold)
            item_n.setForeground(QColor("#00d2ff"))
            self.tabella_casi.setItem(row, 4, item_n)

            item_es = QTableWidgetItem(c.esito.tipo_sortita)
            item_es.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c.esito.positivo:
                item_es.setForeground(QColor("#00e676"))
                item_es.setFont(font_bold)
            elif c.esito.tipo_sortita == "Negativo":
                item_es.setForeground(QColor("#ff5252"))
            else:
                item_es.setForeground(QColor("#ffb74d"))
            self.tabella_casi.setItem(row, 5, item_es)

            colp_str = f"{c.esito.colpo}°" if c.esito.colpo else "-"
            item_colp = QTableWidgetItem(colp_str)
            item_colp.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_casi.setItem(row, 6, item_colp)

            self.tabella_casi.setItem(row, 7, QTableWidgetItem(c.dettaglio_vincite))

            ut_caso = c.vincita_lorda - c.spesa_totale
            item_ut = QTableWidgetItem(f"{ut_caso:+.2f}€")
            item_ut.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item_ut.setForeground(QColor("#00e676") if ut_caso >= 0 else QColor("#ff5252"))
            self.tabella_casi.setItem(row, 8, item_ut)

        # 3. Popola Log + Resoconto Finale
        righe_log = list(ris.log_output)
        righe_log.append("")
        righe_log.append("=" * 60)
        righe_log.append("           RESOCONTO GENERALE TECNICA / SCRIPT")
        righe_log.append("=" * 60)
        righe_log.append(f"Casi Esaminati   : {ris.totale_casi}")
        righe_log.append(f"Casi Vincenti    : {ris.casi_positivi} ({ris.percentuale_esito:.2f}%)")
        righe_log.append(f"Casi Negativi    : {ris.casi_negativi}")
        righe_log.append(f"Casi In Corso    : {ris.casi_in_corso}")
        righe_log.append(f"Colpo Medio      : {ris.colpo_medio:.2f}")
        righe_log.append("-" * 60)
        righe_log.append(f"Estratti Presi   : {ris.totale_estratti}")
        righe_log.append(f"Ambi Presi       : {ris.totale_ambi}")
        righe_log.append(f"Terni Presi      : {ris.totale_terni}")
        righe_log.append(f"Quaterne Prese   : {ris.totale_quaterne}")
        righe_log.append("-" * 60)
        righe_log.append(f"Spesa Totale     : {ris.spesa_complessiva:.2f} €")
        righe_log.append(f"Vincita Lorda    : {ris.vincita_complessiva:.2f} €")
        righe_log.append(f"Utile Netto      : {ris.utile_netto:+.2f} € (ROI: {ris.roi_percentuale:+.2f}%)")
        righe_log.append("=" * 60)
        self.txt_output.setPlainText("\n".join(righe_log))

        self.lbl_stato.setText(
            f"Script eseguito: {ris.totale_casi} casi trovati | "
            f"Esito: {ris.percentuale_esito:.1f}% | Utile: {ris.utile_netto:+.2f} €"
        )

    def _mostra_su_cerchio(self):
        if not self.ultimo_risultato or not self.ultimo_risultato.ultima_previsione:
            QMessageBox.information(self, "Attenzione", "Esegui prima uno script che generi almeno una previsione.")
            return

        ult = self.ultimo_risultato.ultima_previsione
        parent_win = self.window()
        if hasattr(parent_win, "tab_spaziometria") and parent_win.tab_spaziometria:
            parent_win.tab_spaziometria.cerchio.imposta_figura(
                vertici=ult.numeri,
                titolo=f"Previsione Script Caso #{ult.numero_caso} ({','.join(ult.ruote)})"
            )
            if hasattr(parent_win, "tabs"):
                parent_win.tabs.setCurrentWidget(parent_win.tab_spaziometria)

    def esporta_csv(self):
        if not self.ultimo_risultato or not self.ultimo_risultato.casi:
            QMessageBox.information(self, "Esporta", "Nessun resoconto da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Esporta Resoconto Script", "resoconto_script_lotto.csv", "File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("Caso;Concorso;Data;Ruote;Numeri;Esito;Colpo;Spesa;Vincita;Dettaglio\n")
                for c in self.ultimo_risultato.casi:
                    nums = " ".join(str(n) for n in c.numeri)
                    colp = str(c.esito.colpo) if c.esito.colpo else ""
                    f.write(
                        f"{c.numero_caso};{c.id_concorso};{c.data_previsione};"
                        f"{','.join(c.ruote)};{nums};{c.esito.tipo_sortita};{colp};"
                        f"{c.spesa_totale};{c.vincita_lorda};{c.dettaglio_vincite}\n"
                    )
            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", str(e))
