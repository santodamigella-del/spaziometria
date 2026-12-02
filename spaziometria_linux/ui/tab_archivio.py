"""
ui/tab_archivio.py
Scheda per la consultazione dell'archivio, filtri avanzati e ispezione matematica degli estratti.
"""

from typing import Optional, List
from datetime import date
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QSplitter, Qt, QFrame, QFileDialog, QMessageBox
)
from core.models import ArchivioLotto, Estrazione, RUOTE_STANDARD, RUOTE_NOMI
from core.math_utils import (
    figura, cadenza, decina, vertibile, diametrale, diametrale_in_decina,
    complemento_90, complemento_91, distanza_ciclometrica
)


class TabArchivio(QWidget):
    """Scheda di consultazione ed esplorazione delle estrazioni storiche."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Barra dei filtri in alto
        box_filtri = QGroupBox("Filtri di Ricerca Archivio")
        grid_filtri = QGridLayout(box_filtri)

        # Filtro Ruota
        grid_filtri.addWidget(QLabel("Ruota:"), 0, 0)
        self.combo_ruota = QComboBox()
        self.combo_ruota.addItem("TUTTE LE RUOTE", "ALL")
        for r in RUOTE_STANDARD:
            nome_r = "Ruota Nazionale" if r == "NZ" else RUOTE_NOMI.get(r, r)
            self.combo_ruota.addItem(f"{r} - {nome_r}", r)
        self.combo_ruota.currentIndexChanged.connect(self.applica_filtri)
        grid_filtri.addWidget(self.combo_ruota, 0, 1)

        # Filtro Numero Ricercato
        grid_filtri.addWidget(QLabel("Numero Cercato (1-90):"), 0, 2)
        self.spin_numero = QSpinBox()
        self.spin_numero.setRange(0, 90)
        self.spin_numero.setSpecialValueText("Tutti")
        self.spin_numero.valueChanged.connect(self.applica_filtri)
        grid_filtri.addWidget(self.spin_numero, 0, 3)

        # Ultime N estrazioni
        grid_filtri.addWidget(QLabel("Mostra Ultime:"), 0, 4)
        self.spin_ultime = QSpinBox()
        self.spin_ultime.setRange(10, 50000)
        self.spin_ultime.setValue(100)
        self.spin_ultime.valueChanged.connect(self.applica_filtri)
        grid_filtri.addWidget(self.spin_ultime, 0, 5)

        # Pulsante Reset
        btn_reset = QPushButton("Ripristina Filtri")
        btn_reset.clicked.connect(self.reset_filtri)
        grid_filtri.addWidget(btn_reset, 0, 6)

        layout.addWidget(box_filtri)

        # Splitter orizzontale: Tabella estrazioni a sinistra, Ispettore matematico a destra
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Tabella estrazioni
        self.tabella = QTableWidget()
        self.tabella.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabella.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabella.setAlternatingRowColors(True)
        self.tabella.itemSelectionChanged.connect(self._on_selezione_cambiata)
        splitter.addWidget(self.tabella)

        # Pannello Ispettore Estratto
        self.box_ispettore = QGroupBox("Ispettore Matematico ed Estrazione")
        self.box_ispettore.setMinimumWidth(320)
        layout_ispettore = QVBoxLayout(self.box_ispettore)

        # Selettore rapido ruota da ispezionare
        h_isp_ruota = QHBoxLayout()
        h_isp_ruota.addWidget(QLabel("Ruota Ispezionata:"))
        self.combo_ispettore_ruota = QComboBox()
        for r in RUOTE_STANDARD:
            nome_r = "Ruota Nazionale" if r == "NZ" else RUOTE_NOMI.get(r, r)
            self.combo_ispettore_ruota.addItem(f"{r} - {nome_r}", r)
        self.combo_ispettore_ruota.currentIndexChanged.connect(self._on_selezione_cambiata)
        h_isp_ruota.addWidget(self.combo_ispettore_ruota)
        layout_ispettore.addLayout(h_isp_ruota)

        self.lbl_info_concorso = QLabel("Seleziona una riga per visualizzare i dettagli.")
        self.lbl_info_concorso.setStyleSheet("font-weight: bold; color: #00d2ff; font-size: 13px;")
        layout_ispettore.addWidget(self.lbl_info_concorso)

        # Griglia proprietà matematiche
        self.grid_props = QGridLayout()
        props_names = [
            "Figura (1..9):", "Cadenza (0..9):", "Decina (1..9):",
            "Vertibile:", "Diametrale (+45):", "Diametrale Decina (+/-5):",
            "Complemento a 90:", "Complemento a 91:"
        ]
        self.lbl_valori_props = []
        for i, name in enumerate(props_names):
            lbl_titolo = QLabel(name)
            lbl_titolo.setStyleSheet("color: #b0bec5; font-size: 11px;")
            lbl_val = QLabel("-")
            lbl_val.setStyleSheet("font-weight: bold; color: #ffffff; font-size: 12px;")
            self.grid_props.addWidget(lbl_titolo, i, 0)
            self.grid_props.addWidget(lbl_val, i, 1)
            self.lbl_valori_props.append(lbl_val)

        layout_ispettore.addLayout(self.grid_props)

        # Dettaglio Ambi e distanze sulla ruota selezionata
        layout_ispettore.addWidget(QLabel("Distanze ciclometriche estratti ruota:"))
        self.lbl_distanze_ruota = QLabel("-")
        self.lbl_distanze_ruota.setWordWrap(True)
        self.lbl_distanze_ruota.setStyleSheet("background-color: #263238; padding: 6px; border-radius: 4px; color: #a5d6a7;")
        layout_ispettore.addWidget(self.lbl_distanze_ruota)

        layout_ispettore.addStretch()
        splitter.addWidget(self.box_ispettore)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)

        # Barra di stato locale per la scheda
        self.lbl_stato = QLabel("Nessun archivio caricato.")
        self.lbl_stato.setStyleSheet("color: #90a4ae; font-style: italic;")
        layout.addWidget(self.lbl_stato)

    def set_archivio(self, archivio: ArchivioLotto):
        """Riceve l'archivio dal controller principale e popola la tabella."""
        self.archivio = archivio
        self.applica_filtri()

    def reset_filtri(self):
        self.combo_ruota.setCurrentIndex(0)
        self.spin_numero.setValue(0)
        self.spin_ultime.setValue(100)
        self.applica_filtri()

    def applica_filtri(self):
        if not self.archivio or len(self.archivio) == 0:
            self.tabella.setRowCount(0)
            self.lbl_stato.setText("Archivio vuoto.")
            return

        ruota_filtro = self.combo_ruota.currentData()
        num_cercato = self.spin_numero.value()
        limite_ultime = self.spin_ultime.value()

        # Configura colonne della tabella
        if ruota_filtro == "ALL":
            colonne = ["Concorso", "Data"] + [r if r != "NZ" else "NZ (Nazionale)" for r in RUOTE_STANDARD]
        else:
            colonne = ["Concorso", "Data", "1°", "2°", "3°", "4°", "5°"]

        self.tabella.clear()
        self.tabella.setColumnCount(len(colonne))
        self.tabella.setHorizontalHeaderLabels(colonne)

        # Scelta estrazioni da visualizzare (dalla più recente alla più vecchia)
        estrazioni = list(reversed(self.archivio.estrazioni))
        filtrate: List[Estrazione] = []

        for est in estrazioni:
            if num_cercato > 0:
                if ruota_filtro == "ALL":
                    if not any(est.has_numero(r, num_cercato) for r in RUOTE_STANDARD):
                        continue
                else:
                    if not est.has_numero(ruota_filtro, num_cercato):
                        continue

            filtrate.append(est)
            if len(filtrate) >= limite_ultime:
                break

        self.tabella.setRowCount(len(filtrate))
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        for row, est in enumerate(filtrate):
            # Concorso
            item_c = QTableWidgetItem(str(est.id_concorso))
            item_c.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 0, item_c)

            # Data
            item_d = QTableWidgetItem(est.data.strftime("%d/%m/%Y"))
            item_d.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabella.setItem(row, 1, item_d)

            if ruota_filtro == "ALL":
                for c_idx, r in enumerate(RUOTE_STANDARD, 2):
                    nums = est.get_numeri(r)
                    txt = " ".join(f"{n:02d}" for n in nums) if nums else "-"
                    item_r = QTableWidgetItem(txt)
                    item_r.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.tabella.setItem(row, c_idx, item_r)
            else:
                nums = est.get_numeri(ruota_filtro)
                for c_idx in range(5):
                    val_txt = f"{nums[c_idx]:02d}" if len(nums) > c_idx else "-"
                    item_p = QTableWidgetItem(val_txt)
                    item_p.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.tabella.setItem(row, 2 + c_idx, item_p)

        self.lbl_stato.setText(f"Visualizzate {len(filtrate)} estrazioni su {len(self.archivio)} totali.")

    def _on_selezione_cambiata(self):
        sel = self.tabella.selectedItems()
        if not sel:
            return

        row = sel[0].row()
        col = sel[0].column()
        item_concorso = self.tabella.item(row, 0)
        if not item_concorso:
            return

        concorso_id = int(item_concorso.text())
        est = self.archivio.get_by_concorso(concorso_id)
        if not est:
            return

        ruota_filtro = self.combo_ruota.currentData()
        if ruota_filtro == "ALL" and col >= 2:
            r_idx = col - 2
            if r_idx < len(RUOTE_STANDARD):
                r_target = RUOTE_STANDARD[r_idx]
                # Sincronizza combo ispettore senza loop infinito
                self.combo_ispettore_ruota.blockSignals(True)
                self.combo_ispettore_ruota.setCurrentIndex(r_idx)
                self.combo_ispettore_ruota.blockSignals(False)
            else:
                r_target = self.combo_ispettore_ruota.currentData()
        elif ruota_filtro != "ALL":
            r_target = ruota_filtro
        else:
            r_target = self.combo_ispettore_ruota.currentData()

        nums = est.get_numeri(r_target)
        nome_esteso = "Ruota Nazionale" if r_target == "NZ" else RUOTE_NOMI.get(r_target, r_target)
        if not nums:
            self.lbl_info_concorso.setText(f"Concorso {concorso_id} - Dati non disp. per {r_target}")
            return

        self.lbl_info_concorso.setText(f"Concorso {concorso_id} ({est.data.strftime('%d/%m/%Y')}) - {r_target} ({nome_esteso})")

        # Seleziona il primo estratto per visualizzarne le proprietà matematiche
        primo_num = nums[0]
        valori = [
            str(figura(primo_num)),
            str(cadenza(primo_num)),
            str(decina(primo_num)),
            str(vertibile(primo_num)),
            str(diametrale(primo_num)),
            str(diametrale_in_decina(primo_num)),
            str(complemento_90(primo_num)),
            str(complemento_91(primo_num))
        ]

        for lbl, val in zip(self.lbl_valori_props, valori):
            lbl.setText(val)

        # Calcolo distanze ciclometriche tra tutti i 5 estratti della ruota
        dist_strs = []
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                d = distanza_ciclometrica(nums[i], nums[j])
                dist_strs.append(f"{nums[i]}-{nums[j]}: D={d}")

        self.lbl_distanze_ruota.setText(" | ".join(dist_strs))
