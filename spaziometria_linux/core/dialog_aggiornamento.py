"""
ui/dialog_aggiornamento.py
Finestra di dialogo per l'aggiornamento online dell'archivio delle estrazioni.
Utilizza un QThread in background per evitare blocchi dell'interfaccia grafica
e fornisce un log in tempo reale con report di avanzamento.
"""

import os
from typing import Optional
from .qt_compat import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QTextEdit, QProgressBar, QCheckBox, QMessageBox,
    QGroupBox, Qt, Signal, Slot, QtCore
)
from core.models import ArchivioLotto
from core.online_updater import OnlineUpdater, UpdateResult, FONTI_PREDEFINITE


class WorkerAggiornamento(QtCore.QThread):
    """Worker in background per il download e il parsing senza bloccare la GUI."""
    step = Signal(str)
    finito = Signal(object)

    def __init__(self, archivio: Optional[ArchivioLotto], url: str, timeout: int = 15):
        super().__init__()
        self.archivio = archivio
        self.url = url
        self.timeout = timeout

    def run(self):
        try:
            self.step.emit(f"Avvio connessione verso {self.url}...")
            res = OnlineUpdater.esegui_aggiornamento(self.archivio, self.url, timeout=self.timeout)
            self.finito.emit(res)
        except Exception as e:
            err_res = UpdateResult(
                successo=False,
                messaggio=f"Errore imprevisto nel thread: {str(e)}",
                log=[f"Eccezione: {str(e)}"],
                archivio_aggiornato=self.archivio
            )
            self.finito.emit(err_res)


class DialogAggiornamentoOnline(QWidget):
    """
    Finestra di dialogo per l'aggiornamento incrementale dell'archivio del Lotto via Internet.
    """
    archivio_aggiornato = Signal(object, int)  # (NuovoArchivioLotto, count_nuove)

    def __init__(self, archivio_attuale: Optional[ArchivioLotto], file_salvataggio: str = "", parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.archivio_attuale = archivio_attuale
        self.file_salvataggio = file_salvataggio
        self.worker: Optional[WorkerAggiornamento] = None

        self.setWindowTitle("🌐 Aggiornamento Online Archivio Lotto")
        self.resize(680, 520)
        self.setMinimumSize(540, 420)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Stato archivio locale attuale
        box_stato = QGroupBox("Stato Archivio Locale Corrente")
        grid_stato = QGridLayout(box_stato)

        tot = len(self.archivio_attuale) if self.archivio_attuale else 0
        if self.archivio_attuale and tot > 0:
            ultima_est = self.archivio_attuale[-1]
            txt_ultima = f"Concorso {ultima_est.id_concorso} del {ultima_est.data.strftime('%d/%m/%Y')}"
        else:
            txt_ultima = "Nessuna estrazione presente"

        grid_stato.addWidget(QLabel("Estrazioni in archivio:"), 0, 0)
        lbl_tot = QLabel(f"<b>{tot}</b> estrazioni")
        lbl_tot.setStyleSheet("color: #00d2ff;")
        grid_stato.addWidget(lbl_tot, 0, 1)

        grid_stato.addWidget(QLabel("Ultima estrazione nota:"), 1, 0)
        lbl_ult = QLabel(f"<b>{txt_ultima}</b>")
        lbl_ult.setStyleSheet("color: #00e676;")
        grid_stato.addWidget(lbl_ult, 1, 1)

        if self.file_salvataggio:
            grid_stato.addWidget(QLabel("File locale attivo:"), 2, 0)
            lbl_file = QLabel(os.path.basename(self.file_salvataggio))
            lbl_file.setStyleSheet("color: #b0bec5; font-style: italic;")
            grid_stato.addWidget(lbl_file, 2, 1)

        layout.addWidget(box_stato)

        # Selezione Sorgente Remota
        box_sorgente = QGroupBox("Sorgente Online")
        grid_src = QGridLayout(box_sorgente)

        grid_src.addWidget(QLabel("Seleziona Fonte:"), 0, 0)
        self.combo_fonti = QComboBox()
        for nome, url in FONTI_PREDEFINITE.items():
            self.combo_fonti.addItem(nome, url)
        self.combo_fonti.currentIndexChanged.connect(self._on_fonte_cambiata)
        grid_src.addWidget(self.combo_fonti, 0, 1)

        grid_src.addWidget(QLabel("URL Sorgente:"), 1, 0)
        self.txt_url = QLineEdit()
        grid_src.addWidget(self.txt_url, 1, 1)
        self._on_fonte_cambiata(0)

        self.chk_salva_file = QCheckBox("Salva automaticamente le nuove estrazioni sul file locale attivo")
        self.chk_salva_file.setChecked(bool(self.file_salvataggio))
        self.chk_salva_file.setEnabled(bool(self.file_salvataggio))
        grid_src.addWidget(self.chk_salva_file, 2, 0, 1, 2)

        layout.addWidget(box_sorgente)

        # Log e Avanzamento
        box_log = QGroupBox("Avanzamento e Registro Operazioni")
        v_log = QVBoxLayout(box_log)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Modalità indeterminata/pulsante
        self.progress_bar.setVisible(False)
        v_log.addWidget(self.progress_bar)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet(
            "background-color: #16161d; color: #a5d6a7; font-family: monospace; font-size: 11px; border: 1px solid #2a2a38;"
        )
        self.txt_log.setPlaceholderText("I messaggi di connessione e avanzamento appariranno qui...")
        v_log.addWidget(self.txt_log)

        layout.addWidget(box_log)

        # Pulsanti azione
        h_btn = QHBoxLayout()
        self.btn_avvia = QPushButton("Avvia Aggiornamento Online")
        self.btn_avvia.setStyleSheet("background-color: #00897b; color: white; font-weight: bold; padding: 7px 18px;")
        self.btn_avvia.clicked.connect(self.avvia_aggiornamento)
        h_btn.addWidget(self.btn_avvia)

        self.btn_chiudi = QPushButton("Chiudi")
        self.btn_chiudi.clicked.connect(self.close)
        h_btn.addWidget(self.btn_chiudi)

        layout.addLayout(h_btn)

    def _on_fonte_cambiata(self, idx: int):
        val = self.combo_fonti.currentData()
        if val == "AUTO_MULTI":
            self.txt_url.setText("AUTO_MULTI: Scansione a cascata su Xaming, LottoCED, Silop, GitHub, EstrazioniLotto")
            self.txt_url.setReadOnly(True)
        elif val:
            self.txt_url.setText(val)
            self.txt_url.setReadOnly(True)
        else:
            self.txt_url.clear()
            self.txt_url.setReadOnly(False)
            self.txt_url.setFocus()

    def avvia_aggiornamento(self):
        val = self.combo_fonti.currentData()
        if val == "AUTO_MULTI":
            url = "AUTO_MULTI"
        else:
            url = self.txt_url.text().strip()

        if not url:
            QMessageBox.warning(self, "Attenzione", "Inserire un URL sorgente valido per l'aggiornamento.")
            return

        self.btn_avvia.setEnabled(False)
        self.btn_chiudi.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.txt_log.clear()
        self._append_log("Inizializzazione processo di aggiornamento...")

        # Avvia worker thread
        self.worker = WorkerAggiornamento(self.archivio_attuale, url, timeout=15)
        self.worker.step.connect(self._append_log)
        self.worker.finito.connect(self._on_aggiornamento_finito)
        self.worker.start()

    def _append_log(self, msg: str):
        self.txt_log.append(f"• {msg}")

    def _on_aggiornamento_finito(self, res: UpdateResult):
        self.progress_bar.setVisible(False)
        self.btn_avvia.setEnabled(True)
        self.btn_chiudi.setEnabled(True)

        for l in res.log:
            self._append_log(l)

        if not res.successo:
            QMessageBox.critical(
                self,
                "Aggiornamento Fallito",
                f"Si è verificato un errore durante l'aggiornamento:\n{res.messaggio}"
            )
            return

        # Salvataggio su file locale se richiesto
        if self.chk_salva_file.isChecked() and self.file_salvataggio and res.archivio_aggiornato:
            from core.archive_loader import ArchiveLoader
            ok = ArchiveLoader.export_to_csv(res.archivio_aggiornato, self.file_salvataggio)
            if ok:
                self._append_log(f"Archivio salvato con successo su: {self.file_salvataggio}")
            else:
                self._append_log("Attenzione: Impossibile riscrivere il file locale attivo.")

        # Notifica e aggiornamento MainWindow
        if res.nuove_estrazioni > 0:
            QMessageBox.information(
                self,
                "Aggiornamento Riuscito",
                f"Aggiornamento completato con successo!\n\n"
                f"Nuove estrazioni aggiunte: {res.nuove_estrazioni}\n"
                f"Totale estrazioni in archivio: {res.totale_estrazioni}\n"
                f"Data più recente: {res.data_piu_recente.strftime('%d/%m/%Y') if res.data_piu_recente else '-'}"
            )
        else:
            QMessageBox.information(
                self,
                "Archivio Già Aggiornato",
                res.messaggio
            )

        if res.archivio_aggiornato:
            self.archivio_aggiornato.emit(res.archivio_aggiornato, res.nuove_estrazioni)
