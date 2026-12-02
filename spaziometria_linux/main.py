#!/usr/bin/env python3
"""
main.py
Entry point dell'applicazione Spaziometria Linux.
Inizializza la GUI (PyQt6 / PySide6) e carica la finestra principale.
"""

import sys
import os

# Assicura che la directory del progetto sia nel PYTHONPATH
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ui.qt_compat import QApplication, QT_LIB
from ui.main_window import MainWindow


def main():
    # Inizializza l'applicazione Qt
    app = QApplication(sys.argv)
    app.setApplicationName("Spaziometria Linux")
    app.setApplicationDisplayName("Spaziometria Linux")
    app.setOrganizationName("LottoResearch")

    print(f"[Spaziometria Linux] Avvio interfaccia grafica con motore: {QT_LIB}")

    # Crea e mostra la finestra principale
    window = MainWindow()
    window.show()

    # Avvia il loop degli eventi
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
