"""
ui/tab_piramide.py
Interfaccia Grafica per la Piramidazione a 90 e Piramidi Ciclometriche,
ispirata alla celebre funzione di Spaziometria (LuigiB).
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox, QFrame, QCheckBox,
    QLineEdit, QColor, QFont, QSplitter
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.pyramid import PyramidEngine, RisultatoPiramide
from .widget_piramide import PiramideGraficaWidget


class TabPiramide(QWidget):
    """
    Scheda dedicata al calcolo, rappresentazione grafica e verifica statistica
    della Piramide a 90 (Sommativa, Distanze Ciclometriche e Cabalistica).
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[PyramidEngine] = None
        self.ultima_piramide: Optional[RisultatoPiramide] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── 1. Barra Superiore di Configurazione ──────────────────────────────
        box_ctrl = QGroupBox("⚙️ Configurazione Piramide a 90")
        grid_c = QGridLayout(box_ctrl)
        grid_c.setContentsMargins(8, 6, 8, 6)
        grid_c.setHorizontalSpacing(10)
        grid_c.setVerticalSpacing(6)

        # Modalità sorgente dati
        grid_c.addWidget(QLabel("<b>Sorgente:</b>"), 0, 0)
        self.combo_sorgente = QComboBox()
        self.combo_sorgente.addItems(["Da Estrazione Archivio", "Numeri Personalizzati Liberi"])
        self.combo_sorgente.currentIndexChanged.connect(self._on_sorgente_cambiata)
        grid_c.addWidget(self.combo_sorgente, 0, 1)

        # Ruota
        grid_c.addWidget(QLabel("<b>Ruota:</b>"), 0, 2)
        self.combo_ruota = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        self.combo_ruota.currentIndexChanged.connect(self.calcola_piramide)
        grid_c.addWidget(self.combo_ruota, 0, 3)

        # Concorso e Navigazione Rapida
        grid_c.addWidget(QLabel("<b>Concorso:</b>"), 0, 4)
        h_conc = QHBoxLayout()
        self.spin_concorso = QSpinBox()
        self.spin_concorso.setRange(1, 999999)
        self.spin_concorso.setValue(1)
        h_conc.addWidget(self.spin_concorso)

        self.btn_indietro = QPushButton("◀️ -1")
        self.btn_indietro.clicked.connect(self._vai_indietro)
        h_conc.addWidget(self.btn_indietro)

        self.btn_avanti = QPushButton("+1 ▶️")
        self.btn_avanti.clicked.connect(self._vai_avanti)
        h_conc.addWidget(self.btn_avanti)

        self.btn_ultimo = QPushButton("⏭️ Ultimo")
        self.btn_ultimo.clicked.connect(self._vai_ultimo)
        h_conc.addWidget(self.btn_ultimo)
        grid_c.addLayout(h_conc, 0, 5)

        # Riga 1: Tipo Piramide e Input Numeri
        grid_c.addWidget(QLabel("<b>Tipo Piramide:</b>"), 1, 0)
        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems([
            "Sommativa 90 (Classica)",
            "Distanza Ciclometrica",
            "Cabalistica (Cifre)"
        ])
        self.combo_tipo.currentIndexChanged.connect(self.calcola_piramide)
        grid_c.addWidget(self.combo_tipo, 1, 1)

        grid_c.addWidget(QLabel("<b>Numeri Base:</b>"), 1, 2)
        self.txt_numeri_base = QLineEdit()
        self.txt_numeri_base.setPlaceholderText("Es. 10 25 45 60 88 (separati da spazio)")
        self.txt_numeri_base.setEnabled(False)
        grid_c.addWidget(self.txt_numeri_base, 1, 3)

        grid_c.addWidget(QLabel("<b>Colpi Verifica:</b>"), 1, 4)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 24)
        self.spin_colpi.setValue(9)
        grid_c.addWidget(self.spin_colpi, 1, 5)

        # Riga 2: Pulsanti di Azione
        h_btn = QHBoxLayout()
        self.btn_calcola = QPushButton("🚀 Calcola Piramide")
        self.btn_calcola.setStyleSheet(
            "background-color: #00897b; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;"
        )
        self.btn_calcola.clicked.connect(self.calcola_piramide)
        h_btn.addWidget(self.btn_calcola)

        self.btn_mostra_cerchio = QPushButton("⭕ Disegna sul Cerchio")
        self.btn_mostra_cerchio.clicked.connect(self._mostra_su_cerchio)
        h_btn.addWidget(self.btn_mostra_cerchio)

        self.btn_esporta = QPushButton("💾 Esporta Dati...")
        self.btn_esporta.clicked.connect(self.esporta_dati)
        h_btn.addWidget(self.btn_esporta)

        grid_c.addLayout(h_btn, 2, 0, 1, 6)
        layout.addWidget(box_ctrl)

        # ── 2. Splitter: Grafico Piramide a Sinistra & Pronostico a Destra ─────
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Pannello Sinistro: Widget Grafico
        self.widget_grafico = PiramideGraficaWidget()
        splitter.addWidget(self.widget_grafico)

        # Pannello Destro: Pronostico, Esiti e Livelli
        widget_dx = QWidget()
        v_dx = QVBoxLayout(widget_dx)
        v_dx.setContentsMargins(4, 4, 4, 4)
        v_dx.setSpacing(6)

        # Box Pronostico Ricavato
        box_pronostico = QGroupBox("🎯 Pronostico Ricavato dalla Piramide")
        box_pronostico.setStyleSheet("QGroupBox { font-weight: bold; color: #ffd700; }")
        ly_p = QGridLayout(box_pronostico)
        ly_p.setContentsMargins(8, 6, 8, 6)

        ly_p.addWidget(QLabel("<b>Ambata / Capogioco (Vertice):</b>"), 0, 0)
        self.lbl_ambata = QLabel("-")
        self.lbl_ambata.setStyleSheet("color: #ffd700; font-size: 16px; font-weight: bold;")
        ly_p.addWidget(self.lbl_ambata, 0, 1)

        ly_p.addWidget(QLabel("<b>Ambo Principale (Vertice + Vertibile):</b>"), 1, 0)
        self.lbl_ambo = QLabel("-")
        self.lbl_ambo.setStyleSheet("color: #00e676; font-size: 14px; font-weight: bold;")
        ly_p.addWidget(self.lbl_ambo, 1, 1)

        ly_p.addWidget(QLabel("<b>Terzina Consigliata (Ambo + Base):</b>"), 2, 0)
        self.lbl_terzina = QLabel("-")
        self.lbl_terzina.setStyleSheet("color: #00d2ff; font-size: 14px; font-weight: bold;")
        ly_p.addWidget(self.lbl_terzina, 2, 1)
        v_dx.addWidget(box_pronostico)

        # Box Verifica Esito nei Colpi Successivi
        self.box_esito = QGroupBox("📋 Verifica Esito nei Colpi Successivi")
        ly_e = QVBoxLayout(self.box_esito)
        ly_e.setContentsMargins(8, 6, 8, 6)
        self.lbl_esito_desc = QLabel("In attesa di calcolo...")
        self.lbl_esito_desc.setStyleSheet("font-size: 12px; font-weight: bold; color: #b0bec5;")
        ly_e.addWidget(self.lbl_esito_desc)
        v_dx.addWidget(self.box_esito)

        # Tabella Dettagli Piani Piramide
        v_dx.addWidget(QLabel("<b>Dettaglio Livelli della Piramide:</b>"))
        self.tabella_livelli = QTableWidget()
        self.tabella_livelli.setColumnCount(3)
        self.tabella_livelli.setHorizontalHeaderLabels(["Piano", "Numeri del Livello", "Q.tà"])
        self.tabella_livelli.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella_livelli.setAlternatingRowColors(True)
        v_dx.addWidget(self.tabella_livelli, stretch=1)

        splitter.addWidget(widget_dx)
        splitter.setStretchFactor(0, 60)
        splitter.setStretchFactor(1, 40)
        layout.addWidget(splitter, stretch=1)

        # Barra di stato
        self.lbl_stato = QLabel("Pronto per il calcolo della Piramide a 90.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = PyramidEngine(archivio)
        tot = len(archivio)
        if tot > 0:
            self.spin_concorso.setRange(archivio[0].id_concorso, archivio[-1].id_concorso)
            self.spin_concorso.setValue(archivio[-1].id_concorso)
            self.calcola_piramide()
        self.lbl_stato.setText(f"Archivio pronto con {tot} estrazioni storiche.")

    def _on_sorgente_cambiata(self):
        da_estrazione = (self.combo_sorgente.currentIndex() == 0)
        self.combo_ruota.setEnabled(da_estrazione)
        self.spin_concorso.setEnabled(da_estrazione)
        self.btn_indietro.setEnabled(da_estrazione)
        self.btn_avanti.setEnabled(da_estrazione)
        self.btn_ultimo.setEnabled(da_estrazione)
        self.txt_numeri_base.setEnabled(not da_estrazione)

    def _vai_ultimo(self):
        if self.archivio and len(self.archivio) > 0:
            self.spin_concorso.setValue(self.archivio[-1].id_concorso)
            self.calcola_piramide()

    def _vai_indietro(self):
        if not self.archivio or len(self.archivio) == 0:
            return
        try:
            c_att = self.spin_concorso.value()
            idx = self.archivio.get_index_for_concorso(c_att)
            if idx is None:
                # Trova l'estrazione immediatamente precedente a c_att
                for i in range(len(self.archivio) - 1, -1, -1):
                    if self.archivio[i].id_concorso < c_att:
                        idx = i + 1
                        break
            if idx is not None and idx > 0:
                self.spin_concorso.setValue(self.archivio[idx - 1].id_concorso)
                self.calcola_piramide()
        except Exception as e:
            self.lbl_stato.setText(f"Avviso navigazione: {e}")

    def _vai_avanti(self):
        if not self.archivio or len(self.archivio) == 0:
            return
        try:
            c_att = self.spin_concorso.value()
            idx = self.archivio.get_index_for_concorso(c_att)
            if idx is None:
                # Trova l'estrazione immediatamente successiva a c_att
                for i in range(len(self.archivio)):
                    if self.archivio[i].id_concorso > c_att:
                        idx = i - 1
                        break
            if idx is not None and idx < len(self.archivio) - 1:
                self.spin_concorso.setValue(self.archivio[idx + 1].id_concorso)
                self.calcola_piramide()
        except Exception as e:
            self.lbl_stato.setText(f"Avviso navigazione: {e}")

    def calcola_piramide(self):
        modalita_raw = self.combo_tipo.currentText().split()[0]
        modalita = "Sommativa 90" if "Sommativa" in modalita_raw else ("Distanza Ciclometrica" if "Distanza" in modalita_raw else "Cabalistica (Cifre)")
        colpi = self.spin_colpi.value()

        try:
            if self.combo_sorgente.currentIndex() == 0:
                # Da Estrazione Archivio
                if not self.archivio or not self.engine:
                    return
                r_sel = self.combo_ruota.currentData()
                c_sel = self.spin_concorso.value()

                res = self.engine.piramide_da_estrazione(
                    ruota=r_sel,
                    id_concorso_o_idx=c_sel,
                    modalita=modalita,
                    colpi_verifica=colpi
                )
            else:
                # Da Numeri Personalizzati
                txt = self.txt_numeri_base.text().strip()
                if not txt:
                    QMessageBox.warning(self, "Attenzione", "Inserisci almeno 2 numeri separati da spazio.")
                    return
                numeri = [int(x) for x in txt.replace(",", " ").split() if x.isdigit()]
                if len(numeri) < 2:
                    QMessageBox.warning(self, "Attenzione", "Occorrono almeno 2 numeri validi per formare la base.")
                    return

                res = PyramidEngine.calcola_piramide(numeri, modalita=modalita)

            self.ultima_piramide = res
            self._visualizza_risultato(res)

        except Exception as e:
            QMessageBox.critical(self, "Errore Calcolo Piramide", str(e))

    def _visualizza_risultato(self, res: RisultatoPiramide):
        # 1. Aggiorna Grafico
        self.widget_grafico.imposta_piramide(res)

        # 2. Aggiorna Pronostico
        self.lbl_ambata.setText(f"{res.ambata_consigliata:02d}")
        self.lbl_ambo.setText(f"{res.ambo_consigliato[0]:02d} - {res.ambo_consigliato[1]:02d}")
        terz_str = " - ".join(f"{n:02d}" for n in res.terzina_consigliata)
        self.lbl_terzina.setText(terz_str)

        # 3. Aggiorna Verifica Esito
        if res.esito_verifica:
            es = res.esito_verifica
            if es.positivo:
                presi_str = " ".join(f"{n:02d}" for n in es.numeri_usciti)
                self.lbl_esito_desc.setText(
                    f"🟢 ESITO VINCENTE: {es.tipo_sortita.upper()} al {es.colpo}° colpo!\n"
                    f"Data: {es.data_esito.strftime('%d/%m/%Y')} | Numeri sortiti: {presi_str}"
                )
                self.box_esito.setStyleSheet("QGroupBox { font-weight: bold; color: #00e676; }")
            elif es.tipo_sortita == "In corso":
                self.lbl_esito_desc.setText("🟡 PREVISIONE IN CORSO (Colpi non ancora terminati)")
                self.box_esito.setStyleSheet("QGroupBox { font-weight: bold; color: #ffb74d; }")
            else:
                self.lbl_esito_desc.setText(f"🔴 ESITO NEGATIVO entro i {self.spin_colpi.value()} colpi esaminati.")
                self.box_esito.setStyleSheet("QGroupBox { font-weight: bold; color: #ff5252; }")
        else:
            self.lbl_esito_desc.setText("Verifica storica non attiva per numeri personalizzati.")
            self.box_esito.setStyleSheet("QGroupBox { font-weight: bold; color: #90a4ae; }")

        # 4. Aggiorna Tabella Livelli
        font_bold = self.font()
        font_bold.setBold(True)

        self.tabella_livelli.setRowCount(len(res.livelli))
        for row, liv in enumerate(reversed(res.livelli)):
            is_vert = (len(liv.numeri) == 1)
            nome_liv = "VERTICE (Ambata)" if is_vert else (f"Piano {liv.livello} (Base)" if liv.livello == 0 else f"Piano {liv.livello}")

            item_p = QTableWidgetItem(nome_liv)
            item_p.setFont(font_bold)
            if is_vert:
                item_p.setForeground(QColor("#ffd700"))
            self.tabella_livelli.setItem(row, 0, item_p)

            nums_txt = "  ".join(f"{n:02d}" for n in liv.numeri)
            item_nums = QTableWidgetItem(nums_txt)
            item_nums.setFont(font_bold)
            if is_vert:
                item_nums.setForeground(QColor("#ffd700"))
            else:
                item_nums.setForeground(QColor("#00d2ff") if liv.livello == 0 else QColor("#e0e0e0"))
            self.tabella_livelli.setItem(row, 1, item_nums)

            item_q = QTableWidgetItem(str(len(liv.numeri)))
            item_q.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella_livelli.setItem(row, 2, item_q)

        self.lbl_stato.setText(
            f"Piramide calcolata con successo: Base di {len(res.numeri_base)} numeri → Vertice {res.vertice:02d}."
        )

    def _mostra_su_cerchio(self):
        if not self.ultima_piramide:
            QMessageBox.information(self, "Attenzione", "Calcola prima una piramide.")
            return

        parent_win = self.window()
        if hasattr(parent_win, "tab_spaziometria") and parent_win.tab_spaziometria:
            vertici = list(self.ultima_piramide.numeri_base)
            chiusure = [self.ultima_piramide.vertice]
            parent_win.tab_spaziometria.cerchio.imposta_figura(
                vertici=vertici,
                chiusure=chiusure,
                titolo=f"Piramide {self.ultima_piramide.modalita} — Base e Vertice {self.ultima_piramide.vertice:02d}"
            )
            if hasattr(parent_win, "tabs"):
                parent_win.tabs.setCurrentWidget(parent_win.tab_spaziometria)

    def esporta_dati(self):
        if not self.ultima_piramide:
            QMessageBox.information(self, "Esporta", "Nessuna piramide calcolata da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta Piramide Numerica",
            f"piramide_vertice_{self.ultima_piramide.vertice}.txt",
            "File Testo (*.txt);;File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"=== PIRAMIDE NUMERICA DEL LOTTO ({self.ultima_piramide.modalita}) ===\n")
                if self.ultima_piramide.ruota_riferimento:
                    f.write(f"Ruota: {self.ultima_piramide.ruota_riferimento} | Concorso: {self.ultima_piramide.concorso_riferimento}\n")
                f.write(f"Ambata Vertice: {self.ultima_piramide.vertice}\n")
                f.write(f"Ambo Consigliato: {self.ultima_piramide.ambo_consigliato[0]} - {self.ultima_piramide.ambo_consigliato[1]}\n")
                f.write(f"Terzina: {' '.join(str(n) for n in self.ultima_piramide.terzina_consigliata)}\n\n")
                f.write("--- LIVELLI DELLA PIRAMIDE ---\n")
                for liv in reversed(self.ultima_piramide.livelli):
                    riga_str = " ".join(f"{n:02d}" for n in liv.numeri)
                    f.write(f"Livello {liv.livello:02d} ({len(liv.numeri):02d} num): {riga_str}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"Dati salvati in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile esportare: {str(e)}")
