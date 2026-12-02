"""
ui/widget_piramide.py
Widget grafico per la rappresentazione visiva della Piramide Numerica del Lotto,
disegnata con QPainter ad alta risoluzione.
"""

from typing import Optional, List
from .qt_compat import (
    QWidget, QPainter, QPen, QBrush, QColor, QFont, QRectF, Qt, QPointF
)
from engines.pyramid import RisultatoPiramide


class PiramideGraficaWidget(QWidget):
    """
    Disegna graficamente a schermo la piramide a gradoni
    con tasselli numerici, collegamenti e vertice dorato in evidenza.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.piramide: Optional[RisultatoPiramide] = None
        self.setMinimumSize(320, 260)
        self.setStyleSheet("background-color: #121217; border-radius: 6px;")

    def imposta_piramide(self, piramide: Optional[RisultatoPiramide]):
        self.piramide = piramide
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Sfondo scuro
        painter.fillRect(0, 0, w, h, QColor("#121217"))

        if not self.piramide or not self.piramide.livelli:
            painter.setPen(QPen(QColor("#78909c")))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Nessuna piramide calcolata.\nScegli una ruota o inserisci i numeri.")
            return

        livelli = self.piramide.livelli
        num_livelli = len(livelli)

        # Calcola dimensioni ottimali per centrare la piramide
        margine_top = 40
        margine_bottom = 20
        h_disponibile = h - margine_top - margine_bottom

        # Altezza di ogni riga
        riga_h = min(42.0, max(24.0, h_disponibile / num_livelli))
        box_w = min(48.0, max(28.0, riga_h * 1.15))
        box_h = riga_h * 0.82
        spazio_x = 6.0

        # Disegna Titolo in alto
        painter.setPen(QPen(QColor("#80cbc4")))
        font_titolo = QFont("Segoe UI", 11)
        font_titolo.setBold(True)
        painter.setFont(font_titolo)
        titolo = f"PIRAMIDE {self.piramide.modalita.upper()} — VERTICE: {self.piramide.vertice:02d}"
        painter.drawText(QRectF(10, 8, w - 20, 24), Qt.AlignmentFlag.AlignCenter, titolo)

        # Font per i numeri nei tasselli
        font_num = QFont("Segoe UI", int(box_h * 0.42))
        font_num.setBold(True)
        font_vertice = QFont("Segoe UI", int(box_h * 0.46))
        font_vertice.setBold(True)

        # Disegna ciascun livello:
        # I livelli vanno dal vertice (in alto) alla base (in basso), oppure dalla base in basso al vertice in alto
        # Convenzione classica: Vertice in ALTO (livello N-1), Base in BASSO (livello 0)
        for idx_inv, liv in enumerate(reversed(livelli)):
            y_riga = margine_top + idx_inv * riga_h
            n_items = len(liv.numeri)
            larghezza_tot_riga = n_items * box_w + (n_items - 1) * spazio_x
            start_x = (w - larghezza_tot_riga) / 2.0

            is_vertice = (n_items == 1)
            is_penultimo = (n_items == 2)

            for i, num in enumerate(liv.numeri):
                x = start_x + i * (box_w + spazio_x)
                rect_box = QRectF(x, y_riga, box_w, box_h)

                # Colore sfondo e bordo tassello
                if is_vertice:
                    # Vertice in evidenza: Oro brillante
                    pen = QPen(QColor("#ffd700"), 2.2)
                    brush = QBrush(QColor(255, 215, 0, 60))
                    text_color = QColor("#ffd700")
                elif is_penultimo:
                    # Penultimo livello: Ambra
                    pen = QPen(QColor("#ffb74d"), 1.6)
                    brush = QBrush(QColor(255, 183, 77, 40))
                    text_color = QColor("#ffb74d")
                elif liv.livello == 0:
                    # Base della piramide: Ciano
                    pen = QPen(QColor("#00d2ff"), 1.4)
                    brush = QBrush(QColor(0, 210, 255, 30))
                    text_color = QColor("#00d2ff")
                else:
                    # Livelli intermedi: Grigio/Azzurro tenue
                    pen = QPen(QColor("#37474f"), 1.2)
                    brush = QBrush(QColor(38, 50, 56, 40))
                    text_color = QColor("#e0e0e0")

                painter.setPen(pen)
                painter.setBrush(brush)
                painter.drawRoundedRect(rect_box, 5, 5)

                # Testo Numero
                painter.setPen(QPen(text_color))
                painter.setFont(font_vertice if is_vertice else font_num)
                painter.drawText(rect_box, Qt.AlignmentFlag.AlignCenter, f"{num:02d}")
