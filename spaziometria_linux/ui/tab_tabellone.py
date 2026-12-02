"""
ui/tab_tabellone.py
Interfaccia Grafica per il Tabellone Analitico, Sincronismi e Isocronie,
ispirata alla storica funzione di Spaziometria (LuigiB).
"""

from typing import Optional, List, Dict
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox, QFrame, QCheckBox,
    QLineEdit, QColor, QFont, QSplitter
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.tabellone_analitico import (
    TabelloneAnaliticoEngine, RisultatoTabelloneAnalitico,
    TabelloneRuotaCompleto, RigaTabelloneRuota, Sincronismo
)


class TabTabelloneAnalitico(QWidget):
    """
    Scheda per la consultazione del Tabellone Analitico a cascata,
    studio dei sincronismi (ambi/terne sincrone) e navigazione temporale a ritroso.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[TabelloneAnaliticoEngine] = None
        self.ultimo_risultato: Optional[RisultatoTabelloneAnalitico] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── 1. Barra di Controllo Superiore ───────────────────────────────────
        box_ctrl = QGroupBox("⚙️ Opzioni Tabellone Analitico e Navigazione Temporale")
        ly_ctrl = QHBoxLayout(box_ctrl)
        ly_ctrl.setContentsMargins(8, 6, 8, 6)
        ly_ctrl.setSpacing(10)

        # Ruota
        ly_ctrl.addWidget(QLabel("<b>Ruota:</b>"))
        self.combo_ruota = QComboBox()
        self.combo_ruota.addItem("TUTTE LE RUOTE (Panoramica Globale)", "ALL")
        for r in RUOTE_STANDARD:
            self.combo_ruota.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        self.combo_ruota.currentIndexChanged.connect(self._on_filtro_cambiato)
        ly_ctrl.addWidget(self.combo_ruota)

        # Navigazione Concorso (Time Travel)
        ly_ctrl.addWidget(QLabel("<b>Concorso Rif.:</b>"))
        self.spin_concorso = QSpinBox()
        self.spin_concorso.setRange(1, 999999)
        self.spin_concorso.setValue(1)
        self.spin_concorso.setToolTip("Scegli a quale concorso storico calcolare il Tabellone Analitico")
        ly_ctrl.addWidget(self.spin_concorso)

        self.btn_primo = QPushButton("⏮️")
        self.btn_primo.setToolTip("Vai al primo concorso")
        self.btn_primo.clicked.connect(self._vai_primo)
        ly_ctrl.addWidget(self.btn_primo)

        self.btn_indietro = QPushButton("◀️ -1")
        self.btn_indietro.setToolTip("Concorso precedente")
        self.btn_indietro.clicked.connect(self._vai_indietro)
        ly_ctrl.addWidget(self.btn_indietro)

        self.btn_avanti = QPushButton("+1 ▶️")
        self.btn_avanti.setToolTip("Concorso successivo")
        self.btn_avanti.clicked.connect(self._vai_avanti)
        ly_ctrl.addWidget(self.btn_avanti)

        self.btn_ultimo = QPushButton("⏭️ Ultimo")
        self.btn_ultimo.setToolTip("Vai all'ultima estrazione dell'archivio")
        self.btn_ultimo.clicked.connect(self._vai_ultimo)
        ly_ctrl.addWidget(self.btn_ultimo)

        # Ricerca Rapida Numero
        ly_ctrl.addWidget(QLabel("<b>Trova Numero:</b>"))
        self.spin_trova_num = QSpinBox()
        self.spin_trova_num.setRange(0, 90)
        self.spin_trova_num.setValue(0)
        self.spin_trova_num.setSpecialValueText("Nessuno")
        self.spin_trova_num.valueChanged.connect(self._evidenzia_numero_cercato)
        ly_ctrl.addWidget(self.spin_trova_num)

        # Evidenzia Sincronismi
        self.chk_evidenzia_sinc = QCheckBox("Evidenzia Sincroni")
        self.chk_evidenzia_sinc.setChecked(True)
        self.chk_evidenzia_sinc.stateChanged.connect(self._on_filtro_cambiato)
        ly_ctrl.addWidget(self.chk_evidenzia_sinc)

        # Calcola & Esporta
        self.btn_calcola = QPushButton("🔄 Aggiorna")
        self.btn_calcola.setStyleSheet("background-color: #00897b; color: white; font-weight: bold; padding: 4px 10px;")
        self.btn_calcola.clicked.connect(self.calcola_tabellone)
        ly_ctrl.addWidget(self.btn_calcola)

        self.btn_esporta = QPushButton("💾 Esporta CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        ly_ctrl.addWidget(self.btn_esporta)

        layout.addWidget(box_ctrl)

        # ── 2. Splitter Principale: Tabella Tabellone + Pannello Statistiche ────
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Pannello Sinistro: Tabella Principale
        widget_sx = QWidget()
        v_sx = QVBoxLayout(widget_sx)
        v_sx.setContentsMargins(0, 0, 0, 0)
        v_sx.setSpacing(4)

        self.lbl_info_concorso = QLabel("Nessun tabellone calcolato.")
        self.lbl_info_concorso.setStyleSheet("color: #80cbc4; font-weight: bold; font-size: 12px; padding: 2px;")
        v_sx.addWidget(self.lbl_info_concorso)

        self.tabella_tabellone = QTableWidget()
        self.tabella_tabellone.setAlternatingRowColors(True)
        v_sx.addWidget(self.tabella_tabellone)
        splitter.addWidget(widget_sx)

        # Pannello Destro: Schede Sincronismi, Isocronie e Fasce
        widget_dx = QWidget()
        v_dx = QVBoxLayout(widget_dx)
        v_dx.setContentsMargins(0, 0, 0, 0)
        v_dx.setSpacing(4)

        self.tabs_dx = QTabWidget()

        # Tab 1: Classifica Sincronismi Attivi
        p_sinc = QWidget()
        v_sinc = QVBoxLayout(p_sinc)
        v_sinc.setContentsMargins(4, 4, 4, 4)
        self.tabella_sincronismi = QTableWidget()
        self.tabella_sincronismi.setColumnCount(5)
        self.tabella_sincronismi.setHorizontalHeaderLabels([
            "Ruota", "Ritardo", "Tipo Formazione", "Numeri Sincroni", "Posizioni"
        ])
        self.tabella_sincronismi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_sincronismi.setAlternatingRowColors(True)
        v_sinc.addWidget(self.tabella_sincronismi)
        self.tabs_dx.addTab(p_sinc, "⚡ Sincronismi Attivi")

        # Tab 2: Isocronie tra Ruote
        p_iso = QWidget()
        v_iso = QVBoxLayout(p_iso)
        v_iso.setContentsMargins(4, 4, 4, 4)
        self.tabella_isocronie = QTableWidget()
        self.tabella_isocronie.setColumnCount(4)
        self.tabella_isocronie.setHorizontalHeaderLabels([
            "Ritardo", "Ruote Coinvolte", "Tot. Numeri", "Dettaglio Estratti"
        ])
        self.tabella_isocronie.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_isocronie.setAlternatingRowColors(True)
        v_iso.addWidget(self.tabella_isocronie)
        self.tabs_dx.addTab(p_iso, "🌐 Isocronie")

        # Tab 3: Fasce di Ritardo
        p_fasce = QWidget()
        v_fasce = QVBoxLayout(p_fasce)
        v_fasce.setContentsMargins(4, 4, 4, 4)
        self.tabella_fasce = QTableWidget()
        self.tabella_fasce.setColumnCount(3)
        self.tabella_fasce.setHorizontalHeaderLabels([
            "Fascia Ritardo", "Quantità Numeri", "% su 90"
        ])
        self.tabella_fasce.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_fasce.setAlternatingRowColors(True)
        v_fasce.addWidget(self.tabella_fasce)
        self.tabs_dx.addTab(p_fasce, "📊 Fasce Ritardo")

        v_dx.addWidget(self.tabs_dx)
        splitter.addWidget(widget_dx)

        # Proporzioni splitter (65% tabella, 35% sincronismi)
        splitter.setStretchFactor(0, 65)
        splitter.setStretchFactor(1, 35)
        layout.addWidget(splitter, stretch=1)

        # Barra di stato scheda
        self.lbl_stato = QLabel("Pronto per il calcolo del Tabellone Analitico.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = TabelloneAnaliticoEngine(archivio)
        tot = len(archivio)
        if tot > 0:
            self.spin_concorso.setRange(archivio[0].id_concorso, archivio[-1].id_concorso)
            self.spin_concorso.setValue(archivio[-1].id_concorso)
            self.calcola_tabellone()
        self.lbl_stato.setText(f"Archivio pronto con {tot} estrazioni storiche.")

    def _vai_primo(self):
        if self.archivio and len(self.archivio) > 0:
            self.spin_concorso.setValue(self.archivio[0].id_concorso)
            self.calcola_tabellone()

    def _vai_ultimo(self):
        if self.archivio and len(self.archivio) > 0:
            self.spin_concorso.setValue(self.archivio[-1].id_concorso)
            self.calcola_tabellone()

    def _vai_indietro(self):
        if not self.archivio or len(self.archivio) == 0:
            return
        try:
            c_att = self.spin_concorso.value()
            idx = self.archivio.get_index_for_concorso(c_att)
            if idx is None:
                for i in range(len(self.archivio) - 1, -1, -1):
                    if self.archivio[i].id_concorso < c_att:
                        idx = i + 1
                        break
            if idx is not None and idx > 0:
                self.spin_concorso.setValue(self.archivio[idx - 1].id_concorso)
                self.calcola_tabellone()
        except Exception as e:
            self.lbl_stato.setText(f"Avviso navigazione: {e}")

    def _vai_avanti(self):
        if not self.archivio or len(self.archivio) == 0:
            return
        try:
            c_att = self.spin_concorso.value()
            idx = self.archivio.get_index_for_concorso(c_att)
            if idx is None:
                for i in range(len(self.archivio)):
                    if self.archivio[i].id_concorso > c_att:
                        idx = i - 1
                        break
            if idx is not None and idx < len(self.archivio) - 1:
                self.spin_concorso.setValue(self.archivio[idx + 1].id_concorso)
                self.calcola_tabellone()
        except Exception as e:
            self.lbl_stato.setText(f"Avviso navigazione: {e}")

    def _on_filtro_cambiato(self):
        if self.ultimo_risultato:
            self._visualizza_tabellone()

    def calcola_tabellone(self):
        if not self.archivio or not self.engine:
            return

        c_rif = self.spin_concorso.value()
        r_sel = self.combo_ruota.currentData()
        ruote_target = RUOTE_STANDARD if r_sel == "ALL" else [r_sel]

        self.btn_calcola.setEnabled(False)
        self.lbl_stato.setText("Calcolo Tabellone Analitico in corso...")

        try:
            ris = self.engine.calcola_tabellone(id_concorso_o_idx=c_rif, ruote=ruote_target)
            self.ultimo_risultato = ris
            self.lbl_info_concorso.setText(
                f"TABELLONE ANALITICO AL CONCORSO N° {ris.id_concorso_rif} DEL {ris.data_rif.strftime('%d/%m/%Y')} "
                f"({len(ris.tabelloni_ruote)} Ruote analizzate)"
            )
            self._visualizza_tabellone()
            self._visualizza_sincronismi()
            self._visualizza_isocronie()
            self._visualizza_fasce()
            self.lbl_stato.setText(
                f"Tabellone calcolato al concorso {ris.id_concorso_rif} | "
                f"Trovati {len(ris.tutti_sincronismi)} sincronismi attivi."
            )
        except Exception as e:
            QMessageBox.critical(self, "Errore Calcolo Tabellone", str(e))
        finally:
            self.btn_calcola.setEnabled(True)

    def _visualizza_tabellone(self):
        if not self.ultimo_risultato:
            return

        r_sel = self.combo_ruota.currentData()
        evidenzia_sinc = self.chk_evidenzia_sinc.isChecked()
        cerca_n = self.spin_trova_num.value()

        font_bold = self.font()
        font_bold.setBold(True)

        colore_num_vivo = QColor("#00d2ff")
        colore_bg_sinc = QColor(255, 179, 0, 45)      # Ambra
        colore_cercato = QColor("#00e676")           # Verde brillante

        if r_sel != "ALL":
            # ── VISTA SINGOLA RUOTA ───────────────────────────────────────────
            tab_r = self.ultimo_risultato.tabelloni_ruote.get(r_sel)
            if not tab_r:
                return

            self.tabella_tabellone.setColumnCount(9)
            self.tabella_tabellone.setHorizontalHeaderLabels([
                "Ritardo", "Concorso", "Data", "1° Estratto", "2° Estratto", "3° Estratto", "4° Estratto", "5° Estratto", "Formazione Sincrona"
            ])
            self.tabella_tabellone.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            self.tabella_tabellone.setRowCount(len(tab_r.righe))

            for row, riga in enumerate(tab_r.righe):
                # Ritardo
                item_rit = QTableWidgetItem(str(riga.ritardo))
                item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_rit.setFont(font_bold)
                self.tabella_tabellone.setItem(row, 0, item_rit)

                # Concorso e Data
                self.tabella_tabellone.setItem(row, 1, QTableWidgetItem(str(riga.id_concorso)))
                self.tabella_tabellone.setItem(row, 2, QTableWidgetItem(riga.data_concorso.strftime("%d/%m/%Y")))

                # 5 Estratti
                for p in range(5):
                    val = riga.numeri_posizioni[p]
                    if val is not None:
                        item_num = QTableWidgetItem(f"{val:02d}")
                        item_num.setFont(font_bold)
                        item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                        if val == cerca_n:
                            item_num.setForeground(colore_cercato)
                            item_num.setBackground(QColor(0, 230, 118, 70))
                        elif riga.is_sincrono and evidenzia_sinc:
                            item_num.setForeground(QColor("#ffb300"))
                            item_num.setBackground(colore_bg_sinc)
                        else:
                            item_num.setForeground(colore_num_vivo)
                    else:
                        item_num = QTableWidgetItem("·")
                        item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        item_num.setForeground(QColor("#546e7a"))

                    self.tabella_tabellone.setItem(row, 3 + p, item_num)

                # Sincronismo
                if riga.is_sincrono:
                    tipi_sinc = {2: "⚡ Ambo Sincrono", 3: "🔥 Terna Sincrona", 4: "⭐ Quaterna", 5: "👑 Cinquina"}
                    desc = tipi_sinc.get(riga.quantita_vivi, f"Sincrono {riga.quantita_vivi}")
                    item_sinc = QTableWidgetItem(desc)
                    item_sinc.setFont(font_bold)
                    item_sinc.setForeground(QColor("#ffb300"))
                else:
                    item_sinc = QTableWidgetItem("Singolo")
                    item_sinc.setForeground(QColor("#78909c"))

                item_sinc.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabella_tabellone.setItem(row, 8, item_sinc)

        else:
            # ── VISTA MULTI-RUOTA (PANORAMICA TUTTE LE 11 RUOTE) ───────────────
            # Raggruppa per ritardo unificato
            ruote_attive = [r for r in RUOTE_STANDARD if r in self.ultimo_risultato.tabelloni_ruote]
            max_rit_glob = max((tab.max_ritardo for tab in self.ultimo_risultato.tabelloni_ruote.values()), default=0)

            # Colonne: Ritardo + per ogni ruota (Numeri Vivi)
            tot_col = 1 + len(ruote_attive)
            self.tabella_tabellone.setColumnCount(tot_col)
            headers = ["Ritardo"] + [f"{r} ({RUOTE_NOMI.get(r, r)})" for r in ruote_attive]
            self.tabella_tabellone.setHorizontalHeaderLabels(headers)
            self.tabella_tabellone.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

            # Crea mappa ritardo -> {ruota: numeri_vivi}
            mappa_rit_ruote: Dict[int, Dict[str, List[int]]] = {}
            for r in ruote_attive:
                tab_r = self.ultimo_risultato.tabelloni_ruote[r]
                for riga in tab_r.righe:
                    if riga.ritardo not in mappa_rit_ruote:
                        mappa_rit_ruote[riga.ritardo] = {}
                    mappa_rit_ruote[riga.ritardo][r] = riga.numeri_vivi

            ritardi_presenti = sorted(mappa_rit_ruote.keys())
            self.tabella_tabellone.setRowCount(len(ritardi_presenti))

            for row, rit in enumerate(ritardi_presenti):
                item_rit = QTableWidgetItem(str(rit))
                item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_rit.setFont(font_bold)
                self.tabella_tabellone.setItem(row, 0, item_rit)

                dati_r = mappa_rit_ruote[rit]
                for c_idx, r in enumerate(ruote_attive):
                    vivi = dati_r.get(r, [])
                    if vivi:
                        txt = " ".join(f"{n:02d}" for n in vivi)
                        item_v = QTableWidgetItem(txt)
                        item_v.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        item_v.setFont(font_bold)

                        if cerca_n in vivi:
                            item_v.setForeground(colore_cercato)
                            item_v.setBackground(QColor(0, 230, 118, 70))
                        elif len(vivi) >= 2 and evidenzia_sinc:
                            item_v.setForeground(QColor("#ffb300"))
                            item_v.setBackground(colore_bg_sinc)
                        else:
                            item_v.setForeground(colore_num_vivo)
                    else:
                        item_v = QTableWidgetItem("-")
                        item_v.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        item_v.setForeground(QColor("#37474f"))

                    self.tabella_tabellone.setItem(row, 1 + c_idx, item_v)

    def _visualizza_sincronismi(self):
        if not self.ultimo_risultato:
            return

        r_sel = self.combo_ruota.currentData()
        if r_sel == "ALL":
            sinc_list = self.ultimo_risultato.tutti_sincronismi
        else:
            tab_r = self.ultimo_risultato.tabelloni_ruote.get(r_sel)
            sinc_list = tab_r.sincronismi if tab_r else []

        self.tabella_sincronismi.setRowCount(len(sinc_list))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, s in enumerate(sinc_list):
            self.tabella_sincronismi.setItem(row, 0, QTableWidgetItem(s.ruota))

            item_rit = QTableWidgetItem(str(s.ritardo))
            item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_rit.setFont(font_bold)
            item_rit.setForeground(QColor("#00d2ff"))
            self.tabella_sincronismi.setItem(row, 1, item_rit)

            item_tipo = QTableWidgetItem(s.tipo)
            item_tipo.setFont(font_bold)
            item_tipo.setForeground(QColor("#ffb300"))
            self.tabella_sincronismi.setItem(row, 2, item_tipo)

            item_nums = QTableWidgetItem("  ".join(f"{n:02d}" for n in s.numeri))
            item_nums.setFont(font_bold)
            item_nums.setForeground(QColor("#ffffff"))
            self.tabella_sincronismi.setItem(row, 3, item_nums)

            pos_str = " ".join(f"{p}°" for p in s.posizioni)
            self.tabella_sincronismi.setItem(row, 4, QTableWidgetItem(pos_str))

    def _visualizza_isocronie(self):
        if not self.ultimo_risultato:
            return

        isocronie = self.ultimo_risultato.isocronie
        self.tabella_isocronie.setRowCount(len(isocronie))
        font_bold = self.font()
        font_bold.setBold(True)

        for row, iso in enumerate(isocronie):
            item_rit = QTableWidgetItem(str(iso["ritardo"]))
            item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_rit.setFont(font_bold)
            item_rit.setForeground(QColor("#00d2ff"))
            self.tabella_isocronie.setItem(row, 0, item_rit)

            ruote_str = ", ".join(iso["ruote"])
            self.tabella_isocronie.setItem(row, 1, QTableWidgetItem(ruote_str))

            item_tot = QTableWidgetItem(str(iso["totale_numeri"]))
            item_tot.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_isocronie.setItem(row, 2, item_tot)

            dett_str = " | ".join(f"{r}: {' '.join(f'{n:02d}' for n in nums)}" for r, nums in iso["dettaglio"])
            self.tabella_isocronie.setItem(row, 3, QTableWidgetItem(dett_str))

    def _visualizza_fasce(self):
        if not self.ultimo_risultato:
            return

        r_sel = self.combo_ruota.currentData()
        if r_sel != "ALL":
            tab_r = self.ultimo_risultato.tabelloni_ruote.get(r_sel)
            fasce = tab_r.distribuzione_fasce if tab_r else {}
            base_tot = 90
        else:
            fasce = {k: 0 for k in ["0-18", "19-36", "37-54", "55-72", "73-90", ">90"]}
            for tab in self.ultimo_risultato.tabelloni_ruote.values():
                for k, v in tab.distribuzione_fasce.items():
                    fasce[k] = fasce.get(k, 0) + v
            base_tot = 90 * len(self.ultimo_risultato.tabelloni_ruote)

        self.tabella_fasce.setRowCount(len(fasce))
        for row, (f_nome, qta) in enumerate(fasce.items()):
            self.tabella_fasce.setItem(row, 0, QTableWidgetItem(f"Ritardo {f_nome} estrazioni"))
            item_q = QTableWidgetItem(str(qta))
            item_q.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_fasce.setItem(row, 1, item_q)

            pct = (qta / base_tot * 100.0) if base_tot > 0 else 0.0
            item_p = QTableWidgetItem(f"{pct:.1f}%")
            item_p.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_fasce.setItem(row, 2, item_p)

    def _evidenzia_numero_cercato(self):
        self._visualizza_tabellone()

    def esporta_csv(self):
        if not self.ultimo_risultato:
            QMessageBox.information(self, "Esporta", "Nessun tabellone calcolato da esportare.")
            return

        r_sel = self.combo_ruota.currentData()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta Tabellone Analitico",
            f"tabellone_analitico_concorso_{self.ultimo_risultato.id_concorso_rif}_{r_sel}.csv",
            "File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# Tabellone Analitico al Concorso {self.ultimo_risultato.id_concorso_rif} del {self.ultimo_risultato.data_rif}\n")
                if r_sel != "ALL":
                    tab_r = self.ultimo_risultato.tabelloni_ruote[r_sel]
                    f.write("Ritardo;Concorso;Data;P1;P2;P3;P4;P5;TipoSincrono;QuantitaVivi\n")
                    for riga in tab_r.righe:
                        p_str = ";".join(str(n) if n is not None else "" for n in riga.numeri_posizioni)
                        f.write(f"{riga.ritardo};{riga.id_concorso};{riga.data_concorso};{p_str};{riga.is_sincrono};{riga.quantita_vivi}\n")
                else:
                    ruote = [r for r in RUOTE_STANDARD if r in self.ultimo_risultato.tabelloni_ruote]
                    f.write("Ritardo;" + ";".join(ruote) + "\n")
                    # Scrivi righe multi-ruota
                    mappa_rit: Dict[int, Dict[str, str]] = {}
                    for r in ruote:
                        for riga in self.ultimo_risultato.tabelloni_ruote[r].righe:
                            if riga.ritardo not in mappa_rit:
                                mappa_rit[riga.ritardo] = {}
                            mappa_rit[riga.ritardo][r] = " ".join(str(n) for n in riga.numeri_vivi)
                    for rit in sorted(mappa_rit.keys()):
                        r_vals = [mappa_rit[rit].get(r, "") for r in ruote]
                        f.write(f"{rit};" + ";".join(r_vals) + "\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile esportare: {str(e)}")
