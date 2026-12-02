"""
ui/tab_spaziometria.py
Scheda di ricerca strutture spaziometriche e ciclometriche collegate
all'interattivo Cerchio Ciclometrico 1..90.
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QSplitter, Qt, QFileDialog, QMessageBox, QFrame
)
from core.models import ArchivioLotto, SegnaleCiclometrico, RUOTE_STANDARD, RUOTE_NOMI
from engines.cyclometry import CyclometryEngine
from .widget_cerchio import CerchioCiclometricoWidget


class TabSpaziometria(QWidget):
    """Scheda per la ricerca e visualizzazione grafica di figure ciclometriche."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.archivio: Optional[ArchivioLotto] = None
        self.engine: Optional[CyclometryEngine] = None
        self.segnali_trovati: List[SegnaleCiclometrico] = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Pannello filtri e configurazione
        box_form = QGroupBox("Parametri di Ricerca Ciclometrica e Spaziometrica")
        grid_form = QGridLayout(box_form)

        # Tipo Figura
        grid_form.addWidget(QLabel("Tipo Struttura:"), 0, 0)
        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems([
            "Distanze Uguali / Isometrie",
            "Triangoli Isosceli",
            "Triangoli Equilateri",
            "Rettangoli Ciclometrici",
            "Quadrati Ciclometrici",
            "Simmetrie Ciclometriche",
            "Trapezi Ciclometrici"
        ])
        grid_form.addWidget(self.combo_tipo, 0, 1)

        # Ruota 1 e Ruota 2
        grid_form.addWidget(QLabel("Ruota 1:"), 0, 2)
        self.combo_r1 = QComboBox()
        self.combo_r1.addItem("TUTTE LE COPPIE", "ALL")
        for r in RUOTE_STANDARD:
            self.combo_r1.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_r1, 0, 3)

        grid_form.addWidget(QLabel("Ruota 2:"), 0, 4)
        self.combo_r2 = QComboBox()
        self.combo_r2.addItem("AUTOMATICA / TUTTE", "ALL")
        for r in RUOTE_STANDARD:
            self.combo_r2.addItem(f"{r} - {RUOTE_NOMI.get(r, r)}", r)
        grid_form.addWidget(self.combo_r2, 0, 5)

        # Distanza Ciclometrica Fissata
        grid_form.addWidget(QLabel("Distanza Target:"), 1, 0)
        self.spin_distanza = QSpinBox()
        self.spin_distanza.setRange(0, 45)
        self.spin_distanza.setSpecialValueText("Tutte (1..45)")
        grid_form.addWidget(self.spin_distanza, 1, 1)

        # Isotopia
        self.chk_isotopia = QCheckBox("Richiedi Isotopia (Stesse posizioni)")
        grid_form.addWidget(self.chk_isotopia, 1, 2, 1, 2)

        # Colpi di verifica
        grid_form.addWidget(QLabel("Colpi di Verifica Esito:"), 1, 4)
        self.spin_colpi = QSpinBox()
        self.spin_colpi.setRange(1, 18)
        self.spin_colpi.setValue(9)
        grid_form.addWidget(self.spin_colpi, 1, 5)

        # Ultime estrazioni
        grid_form.addWidget(QLabel("Scansione Ultime:"), 2, 0)
        self.spin_ultime = QSpinBox()
        self.spin_ultime.setRange(10, 10000)
        self.spin_ultime.setValue(50)
        grid_form.addWidget(self.spin_ultime, 2, 1)

        # Pulsanti azione
        btn_layout = QHBoxLayout()
        self.btn_cerca = QPushButton("Cerca Strutture Ciclometriche")
        self.btn_cerca.setStyleSheet("background-color: #00897b; font-weight: bold; color: white; padding: 6px 14px;")
        self.btn_cerca.clicked.connect(self.esegui_scansione)
        btn_layout.addWidget(self.btn_cerca)

        self.btn_esporta = QPushButton("Esporta Risultati CSV...")
        self.btn_esporta.clicked.connect(self.esporta_csv)
        btn_layout.addWidget(self.btn_esporta)

        grid_form.addLayout(btn_layout, 2, 2, 1, 4)
        layout.addWidget(box_form)

        # Splitter orizzontale: Tabella a sinistra, Cerchio a destra
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Tabella Risultati
        self.tabella = QTableWidget()
        self.tabella.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabella.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabella.setAlternatingRowColors(True)
        self.tabella.itemSelectionChanged.connect(self._on_riga_selezionata)

        colonne = ["Concorso", "Data", "Tipo", "Ruote", "Numeri", "Distanze", "Chiusure", "Esito"]
        self.tabella.setColumnCount(len(colonne))
        self.tabella.setHorizontalHeaderLabels(colonne)
        self.tabella.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        splitter.addWidget(self.tabella)

        # Cerchio ciclometrico
        pannello_cerchio = QFrame()
        layout_cerchio = QVBoxLayout(pannello_cerchio)
        layout_cerchio.setContentsMargins(0, 0, 0, 0)

        self.cerchio = CerchioCiclometricoWidget()
        layout_cerchio.addWidget(self.cerchio)

        # Controlli del cerchio
        barra_cerchio = QHBoxLayout()
        btn_senso = QPushButton("Inverti Senso")
        btn_senso.clicked.connect(self.cerchio.toggle_orario)
        barra_cerchio.addWidget(btn_senso)

        btn_pulisci = QPushButton("Pulisci")
        btn_pulisci.clicked.connect(self.cerchio.pulisci)
        barra_cerchio.addWidget(btn_pulisci)

        btn_salva_img = QPushButton("Salva Immagine...")
        btn_salva_img.clicked.connect(self.cerchio.esporta_immagine)
        barra_cerchio.addWidget(btn_salva_img)

        layout_cerchio.addLayout(barra_cerchio)
        splitter.addWidget(pannello_cerchio)

        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 4)
        layout.addWidget(splitter)

        # Stato
        self.lbl_stato = QLabel("Pronto per la ricerca ciclometrica.")
        self.lbl_stato.setStyleSheet("color: #90a4ae;")
        layout.addWidget(self.lbl_stato)

    def set_archivio(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.engine = CyclometryEngine(archivio)
        self.lbl_stato.setText(f"Archivio pronto: {len(archivio)} estrazioni disponibili.")

    def esegui_scansione(self):
        if not self.archivio or not self.engine:
            QMessageBox.warning(self, "Attenzione", "Caricare prima un archivio estrazioni.")
            return

        tipo_sel = self.combo_tipo.currentText()
        r1_val = self.combo_r1.currentData()
        r2_val = self.combo_r2.currentData()
        dist_target = self.spin_distanza.value() if self.spin_distanza.value() > 0 else None
        isotopia = self.chk_isotopia.isChecked()
        colpi = self.spin_colpi.value()
        ultime = self.spin_ultime.value()

        # Determina ruote target
        target_ruote = RUOTE_STANDARD.copy()
        if r1_val != "ALL" and r2_val != "ALL" and r1_val != r2_val:
            target_ruote = [r1_val, r2_val]
        elif r1_val != "ALL":
            target_ruote = [r1_val] + [r for r in RUOTE_STANDARD if r != r1_val]

        tot_est = len(self.archivio)
        start_idx = max(0, tot_est - ultime)

        self.btn_cerca.setEnabled(False)
        self.lbl_stato.setText("Scansione in corso...")

        try:
            if "Distanze Uguali" in tipo_sel:
                risultati = self.engine.cerca_distanze_uguali(
                    distanza_target=dist_target,
                    ruote=target_ruote,
                    isotopia=isotopia,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Triangoli Isosceli" in tipo_sel:
                risultati = self.engine.cerca_triangoli(
                    tipo_triangolo="Isoscele",
                    ruote=target_ruote,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Triangoli Equilateri" in tipo_sel:
                risultati = self.engine.cerca_triangoli(
                    tipo_triangolo="Equilatero",
                    ruote=target_ruote,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Rettangoli" in tipo_sel:
                risultati = self.engine.cerca_rettangoli_quadrati(
                    tipo_figura="Rettangolo",
                    ruote=target_ruote,
                    isotopia=isotopia,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Quadrati" in tipo_sel:
                risultati = self.engine.cerca_rettangoli_quadrati(
                    tipo_figura="Quadrato",
                    ruote=target_ruote,
                    isotopia=isotopia,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Simmetrie" in tipo_sel:
                risultati = self.engine.cerca_simmetrie(
                    ruote=target_ruote,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            elif "Trapezi" in tipo_sel:
                risultati = self.engine.cerca_trapezi(
                    ruote=target_ruote,
                    start_idx=start_idx,
                    colpi_verifica=colpi
                )
            else:
                risultati = []

            self.segnali_trovati = risultati
            self._popola_tabella(risultati)
            self.lbl_stato.setText(f"Trovate {len(risultati)} strutture ciclometriche.")
        finally:
            self.btn_cerca.setEnabled(True)

    def _popola_tabella(self, segnali: List[SegnaleCiclometrico]):
        self.tabella.setRowCount(len(segnali))

        for row, seg in enumerate(segnali):
            self.tabella.setItem(row, 0, QTableWidgetItem(str(seg.id_concorso)))
            self.tabella.setItem(row, 1, QTableWidgetItem(seg.data.strftime("%d/%m/%Y")))
            self.tabella.setItem(row, 2, QTableWidgetItem(seg.tipo))
            self.tabella.setItem(row, 3, QTableWidgetItem("-".join(seg.ruote)))
            self.tabella.setItem(row, 4, QTableWidgetItem(", ".join(f"{n:02d}" for n in seg.numeri)))
            self.tabella.setItem(row, 5, QTableWidgetItem(", ".join(str(d) for d in seg.distanze)))
            self.tabella.setItem(row, 6, QTableWidgetItem(", ".join(f"{c:02d}" for c in seg.chiusure)))

            # Formattazione esito
            if seg.esito:
                if seg.esito.positivo:
                    esito_txt = f"{seg.esito.tipo_sortita} al {seg.esito.colpo}° C. ({seg.esito.ruota_esito})"
                else:
                    esito_txt = seg.esito.tipo_sortita
            else:
                esito_txt = "-"

            item_esito = QTableWidgetItem(esito_txt)
            if seg.esito and seg.esito.positivo:
                item_esito.setForeground(Qt.GlobalColor.green)
            elif seg.esito and seg.esito.tipo_sortita == "Negativo":
                item_esito.setForeground(Qt.GlobalColor.red)
            self.tabella.setItem(row, 7, item_esito)

    def _on_riga_selezionata(self):
        sel = self.tabella.selectedItems()
        if not sel:
            return

        row = sel[0].row()
        if 0 <= row < len(self.segnali_trovati):
            seg = self.segnali_trovati[row]
            titolo = f"{seg.tipo} - {', '.join(seg.ruote)} ({seg.data.strftime('%d/%m/%Y')})"
            self.cerchio.imposta_figura(
                vertici=seg.numeri,
                chiusure=seg.chiusure,
                distanze=seg.distanze,
                titolo=titolo
            )

    def esporta_csv(self):
        if not self.segnali_trovati:
            QMessageBox.information(self, "Esporta", "Nessun risultato da esportare.")
            return

        path, _ = QFileDialog.getSaveFileName(self, "Esporta Risultati Ciclometria", "risultati_ciclometria.csv", "File CSV (*.csv)")
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("Concorso;Data;Tipo;Ruote;Numeri;Distanze;Chiusure;Esito;Colpo;DataEsito;RuotaEsito\n")
                for s in self.segnali_trovati:
                    nums_str = " ".join(str(n) for n in s.numeri)
                    dist_str = " ".join(str(d) for d in s.distanze)
                    chius_str = " ".join(str(c) for c in s.chiusure)
                    esito_str = s.esito.tipo_sortita if s.esito else ""
                    colpo_str = str(s.esito.colpo) if (s.esito and s.esito.colpo) else ""
                    data_esito_str = s.esito.data_esito.strftime("%Y-%m-%d") if (s.esito and s.esito.data_esito) else ""
                    ruota_esito_str = s.esito.ruota_esito if (s.esito and s.esito.ruota_esito) else ""

                    f.write(f"{s.id_concorso};{s.data.strftime('%Y-%m-%d')};{s.tipo};{'-'.join(s.ruote)};{nums_str};{dist_str};{chius_str};{esito_str};{colpo_str};{data_esito_str};{ruota_esito_str}\n")

            QMessageBox.information(self, "Esportazione Riuscita", f"File salvato con successo:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Impossibile salvare il file: {str(e)}")
