"""
ui/tab_formazioni.py
Interfaccia Grafica per lo studio statistico delle Formazioni Classiche e Tradizionali del Lotto
(Figure, Cadenze, Decine, Radicali, Gemelli, Vertibili, Diametrali, Terzine Simmetriche),
ispirata alla celebre funzione di Spaziometria (LuigiB).
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QTabWidget, Qt, QFileDialog, QMessageBox, QFrame, QCheckBox,
    QLineEdit, QColor, QFont
)
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from engines.formazioni_classiche import (
    FormazioniClassicheEngine, StatisticaFormazione
)


class TabFormazioniClassiche(QWidget):
    """
    Scheda per la consultazione statistica delle formazioni tradizionali
    con analisi di frequenza, ritardo attuale, storico max, indice R/S e disegno sul cerchio.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[FormazioniClassicheEngine] = None
        self.statistiche_correnti: List[StatisticaFormazione] = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── 1. Barra di Configurazione e Filtri ────────────────────────────────
        box_filtri = QGroupBox("⚙️ Parametri Analisi Formazioni Tradizionali")
        grid_f = QGridLayout(box_filtri)
        grid_f.setContentsMargins(8, 6, 8, 6)
        grid_f.setHorizontalSpacing(10)
        grid_f.setVerticalSpacing(6)

        # Categoria Formazione
        grid_f.addWidget(QLabel("<b>Categoria:</b>"), 0, 0)
        self.combo_categoria = QComboBox()
        self.combo_categoria.addItem("TUTTE LE CATEGORIE", "ALL")
        grid_f.addWidget(self.combo_categoria, 0, 1)

        # Ruota
        grid_f.addWidget(QLabel("<b>Ruota:</b>"), 0, 2)
        self.combo_ruota = QComboBox()
        for r in RUOTE_STANDARD:
            self.combo_ruota.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        self.combo_ruota.addItem("TUTTE LE RUOTE (Unificate)", "ALL")
        grid_f.addWidget(self.combo_ruota, 0, 3)

        # Sorte (Estratto, Ambo, Terno)
        grid_f.addWidget(QLabel("<b>Sorte:</b>"), 0, 4)
        self.combo_sorte = QComboBox()
        self.combo_sorte.addItems(["Estratto", "Ambo", "Terno"])
        grid_f.addWidget(self.combo_sorte, 0, 5)

        # Ricerca Testuale Rapida
        grid_f.addWidget(QLabel("<b>Filtra per Nome/Numero:</b>"), 1, 0)
        self.txt_cerca = QLineEdit()
        self.txt_cerca.setPlaceholderText("Es. Figura 1, Cadenza 7, 90...")
        self.txt_cerca.textChanged.connect(self._filtra_tabella)
        grid_f.addWidget(self.txt_cerca, 1, 1, 1, 2)

        # Pulsanti di Azione
        h_btn = QHBoxLayout()
        self.btn_elabora = QPushButton("🚀 Calcola Statistiche Formazioni")
        self.btn_elabora.setStyleSheet(
            "background-color: #00897b; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;"
        )
        self.btn_elabora.clicked.connect(self.elabora_statistiche)
        h_btn.addWidget(self.btn_elabora)

        self.btn_mostra_cerchio = QPushButton("⭕ Disegna sul Cerchio")
        self.btn_mostra_cerchio.setToolTip("Disegna i numeri della formazione selezionata sul Cerchio Ciclometrico")
        self.btn_mostra_cerchio.clicked.connect(self._mostra_su_cerchio)
        h_btn.addWidget(self.btn_mostra_cerchio)

        self.btn_esporta = QPushButton("💾 Esporta CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        h_btn.addWidget(self.btn_esporta)

        grid_f.addLayout(h_btn, 1, 3, 1, 3)
        layout.addWidget(box_filtri)

        # ── 2. Card KPI Riassuntive ───────────────────────────────────────────
        box_kpi = QGroupBox("Riepilogo e Top Ritardatari")
        ly_kpi = QHBoxLayout(box_kpi)
        ly_kpi.setContentsMargins(6, 4, 6, 4)

        self.kpi_totale = self._crea_card("Formazioni Analizzate", "0")
        self.kpi_top_rit = self._crea_card("Top Ritardo Attuale", "-")
        self.kpi_top_max = self._crea_card("Max Storico Rilevato", "0")
        self.kpi_top_rs = self._crea_card("Top Indice R/S", "0.000")
        self.kpi_media_freq = self._crea_card("Frequenza Media", "0.0")

        ly_kpi.addWidget(self.kpi_totale)
        ly_kpi.addWidget(self.kpi_top_rit)
        ly_kpi.addWidget(self.kpi_top_max)
        ly_kpi.addWidget(self.kpi_top_rs)
        ly_kpi.addWidget(self.kpi_media_freq)
        layout.addWidget(box_kpi)

        # ── 3. Tabella dei Risultati Dettagliata ───────────────────────────────
        self.tabella = QTableWidget()
        self.tabella.setColumnCount(11)
        self.tabella.setHorizontalHeaderLabels([
            "Categoria", "Nome Formazione", "Numeri", "Q.tà", "Ruota", "Sorte",
            "Frequenza", "Rit. Attuale", "Rit. Storico", "Indice R/S", "Ultimo Esito"
        ])
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabella.setAlternatingRowColors(True)
        self.tabella.setSortingEnabled(True)
        self.tabella.itemDoubleClicked.connect(self._on_doppio_clic_riga)
        layout.addWidget(self.tabella, stretch=1)

        # Barra di stato
        self.lbl_stato = QLabel("Pronto per l'analisi delle formazioni classiche.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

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
        self.engine = FormazioniClassicheEngine(archivio)
        tot = len(archivio)

        # Popola categorie disponibili
        self.combo_categoria.clear()
        self.combo_categoria.addItem("TUTTE LE CATEGORIE", "ALL")
        for cat in self.engine.categorie_disponibili():
            self.combo_categoria.addItem(cat, cat)

        self.lbl_stato.setText(f"Archivio pronto con {tot} estrazioni storiche.")
        self.elabora_statistiche()

    def elabora_statistiche(self):
        if not self.archivio or not self.engine:
            return

        cat_sel = self.combo_categoria.currentData()
        ruota_sel = self.combo_ruota.currentData()
        sorte_sel = self.combo_sorte.currentText()

        categoria = None if cat_sel == "ALL" else cat_sel

        self.btn_elabora.setEnabled(False)
        self.lbl_stato.setText(f"Calcolo formazioni in corso ({cat_sel} su {ruota_sel})...")

        try:
            stats = self.engine.analizza_formazioni(
                categoria=categoria,
                ruota=ruota_sel,
                sorte=sorte_sel
            )
            self.statistiche_correnti = stats
            self._popola_tabella(stats)
            self._aggiorna_kpi(stats)
            self.lbl_stato.setText(
                f"Analisi completata: {len(stats)} formazioni elaborate su {ruota_sel} per {sorte_sel}."
            )
        except Exception as e:
            QMessageBox.critical(self, "Errore Analisi Formazioni", str(e))
        finally:
            self.btn_elabora.setEnabled(True)

    def _aggiorna_kpi(self, stats: List[StatisticaFormazione]):
        if not stats:
            self._aggiorna_card(self.kpi_totale, "0")
            self._aggiorna_card(self.kpi_top_rit, "-")
            self._aggiorna_card(self.kpi_top_max, "0")
            self._aggiorna_card(self.kpi_top_rs, "0.000")
            self._aggiorna_card(self.kpi_media_freq, "0.0")
            return

        self._aggiorna_card(self.kpi_totale, str(len(stats)))

        # Top Ritardo Attuale
        top_rit = max(stats, key=lambda s: s.ritardo_attuale)
        self._aggiorna_card(self.kpi_top_rit, f"{top_rit.nome}: {top_rit.ritardo_attuale} est.", "#ff5252")

        # Max Storico Rilevato
        top_max = max(stats, key=lambda s: s.ritardo_massimo)
        self._aggiorna_card(self.kpi_top_max, f"{top_max.ritardo_massimo} est.", "#ffb74d")

        # Top Indice R/S
        top_rs = max(stats, key=lambda s: s.indice_rs)
        col_rs = "#ff5252" if top_rs.indice_rs >= 0.8 else ("#ffb74d" if top_rs.indice_rs >= 0.5 else "#00e676")
        self._aggiorna_card(self.kpi_top_rs, f"{top_rs.indice_rs:.3f}", col_rs)

        # Frequenza Media
        media_f = sum(s.frequenza for s in stats) / len(stats)
        self._aggiorna_card(self.kpi_media_freq, f"{media_f:.1f}", "#29b6f6")

    def _popola_tabella(self, stats: List[StatisticaFormazione]):
        self.tabella.setSortingEnabled(False)
        self.tabella.setRowCount(len(stats))

        font_bold = self.font()
        font_bold.setBold(True)

        for row, s in enumerate(stats):
            self.tabella.setItem(row, 0, QTableWidgetItem(s.categoria))

            item_nome = QTableWidgetItem(s.nome)
            item_nome.setFont(font_bold)
            item_nome.setForeground(QColor("#00d2ff"))
            self.tabella.setItem(row, 1, item_nome)

            nums_str = " ".join(f"{n:02d}" for n in s.numeri)
            self.tabella.setItem(row, 2, QTableWidgetItem(nums_str))

            item_q = QTableWidgetItem(str(s.quantita_numeri))
            item_q.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 3, item_q)

            self.tabella.setItem(row, 4, QTableWidgetItem(s.ruota))
            self.tabella.setItem(row, 5, QTableWidgetItem(s.sorte))

            item_freq = QTableWidgetItem()
            item_freq.setData(Qt.ItemDataRole.DisplayRole, s.frequenza)
            item_freq.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 6, item_freq)

            item_rit = QTableWidgetItem()
            item_rit.setData(Qt.ItemDataRole.DisplayRole, s.ritardo_attuale)
            item_rit.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_rit.setFont(font_bold)
            if s.indice_rs >= 0.8:
                item_rit.setForeground(QColor("#ff5252"))
            elif s.indice_rs >= 0.5:
                item_rit.setForeground(QColor("#ffb74d"))
            else:
                item_rit.setForeground(QColor("#00e676"))
            self.tabella.setItem(row, 7, item_rit)

            item_max = QTableWidgetItem()
            item_max.setData(Qt.ItemDataRole.DisplayRole, s.ritardo_massimo)
            item_max.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 8, item_max)

            item_rs = QTableWidgetItem()
            item_rs.setData(Qt.ItemDataRole.DisplayRole, s.indice_rs)
            item_rs.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_rs.setFont(font_bold)
            if s.indice_rs >= 0.8:
                item_rs.setForeground(QColor("#ff5252"))
            elif s.indice_rs >= 0.5:
                item_rs.setForeground(QColor("#ffb74d"))
            self.tabella.setItem(row, 9, item_rs)

            if s.data_ultimo_esito:
                presi_str = " ".join(f"{n:02d}" for n in s.numeri_ultimo_esito)
                desc_ult = f"{s.data_ultimo_esito.strftime('%d/%m/%Y')} (n: {presi_str})"
            else:
                desc_ult = "Mai uscita nell'archivio"
            self.tabella.setItem(row, 10, QTableWidgetItem(desc_ult))

        self.tabella.setSortingEnabled(True)

    def _filtra_tabella(self):
        query = self.txt_cerca.text().strip().lower()
        if not query:
            for r in range(self.tabella.rowCount()):
                self.tabella.setRowHidden(r, False)
            return

        for r in range(self.tabella.rowCount()):
            nome = self.tabella.item(r, 1).text().lower()
            numeri = self.tabella.item(r, 2).text().lower()
            cat = self.tabella.item(r, 0).text().lower()
            match = (query in nome) or (query in numeri) or (query in cat)
            self.tabella.setRowHidden(r, not match)

    def _on_doppio_clic_riga(self, item: QTableWidgetItem):
        self._mostra_su_cerchio()

    def _mostra_su_cerchio(self):
        row = self.tabella.currentRow()
        if row < 0 or row >= len(self.statistiche_correnti):
            QMessageBox.information(self, "Attenzione", "Seleziona prima una formazione dalla tabella.")
            return

        nome_form = self.tabella.item(row, 1).text()
        nums_str = self.tabella.item(row, 2).text()
        try:
            numeri = [int(x) for x in nums_str.split()]
        except Exception:
            return

        parent_win = self.window()
        if hasattr(parent_win, "tab_spaziometria") and parent_win.tab_spaziometria:
            parent_win.tab_spaziometria.cerchio.imposta_figura(
                vertici=numeri,
                titolo=f"Formazione Classica: {nome_form} ({len(numeri)} numeri)"
            )
            if hasattr(parent_win, "tabs"):
                parent_win.tabs.setCurrentWidget(parent_win.tab_spaziometria)

    def esporta_csv(self):
        if not self.statistiche_correnti:
            QMessageBox.information(self, "Esporta", "Nessuna statistica calcolata da esportare.")
            return

        ruota_sel = self.combo_ruota.currentData()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta Statistiche Formazioni Classiche",
            f"statistiche_formazioni_{ruota_sel}.csv",
            "File CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("Categoria;NomeFormazione;Numeri;Quantita;Ruota;Sorte;Frequenza;RitardoAttuale;RitardoMassimo;IndiceRS;UltimoEsito\n")
                for s in self.statistiche_correnti:
                    nums_str = " ".join(str(n) for n in s.numeri)
                    ult_str = s.data_ultimo_esito.strftime('%Y-%m-%d') if s.data_ultimo_esito else ""
                    f.write(f"{s.categoria};{s.nome};{nums_str};{s.quantita_numeri};{s.ruota};{s.sorte};{s.frequenza};{s.ritardo_attuale};{s.ritardo_massimo};{s.indice_rs};{ult_str}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato in:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile esportare: {str(e)}")
