"""
ui/widget_cerchio.py
Widget interattivo ad alta risoluzione del Cerchio Ciclometrico (1..90).
Disegnato con QPainter con supporto per corde, poligoni, distanze, numeri di chiusura,
hover tooltip interattivo con proprietà matematiche ed esportazione immagine.
"""

import math
from typing import List, Tuple, Optional, Set, Dict
from .qt_compat import (
    QWidget, QPainter, QPen, QBrush, QColor, QFont, QPointF, QRectF,
    QPainterPath, Qt, Signal, QFileDialog, QMessageBox, QMenu, QAction
)
from core.math_utils import (
    fuori90, distanza_ciclometrica, figura, cadenza, decina,
    vertibile, diametrale, diametrale_in_decina, complemento_90, complemento_91
)


class CerchioCiclometricoWidget(QWidget):
    """
    Cerchio ciclometrico a 90 punti interattivo.
    """
    numero_selezionato = Signal(int)
    selezione_cambiata = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 420)
        self.setMouseTracking(True)

        # Stato geometrico
        self.numeri_vertici: List[int] = []
        self.numeri_chiusura: List[int] = []
        self.distanze_figura: List[int] = []
        self.titolo_figura: str = ""
        self.asse_simmetria: Optional[int] = None
        self.orario: bool = True  # Progressione oraria

        # Interazione utente
        self.hovered_num: Optional[int] = None
        self.numeri_selezionati_manuali: Set[int] = set()

        # Colori e stili (Palette moderna e contrastata)
        self.colore_sfondo = QColor("#1e1e24")
        self.colore_anello = QColor("#3a3a46")
        self.colore_testo = QColor("#e0e0e8")
        self.colore_vertici = QColor("#00d2ff")        # Ciano luminoso
        self.colore_fill_poligono = QColor(0, 210, 255, 45)
        self.colore_corde = QColor("#00e676")          # Verde smeraldo
        self.colore_chiusura = QColor("#ff9100")       # Arancio dorato
        self.colore_hover = QColor("#ffeb3b")          # Giallo acceso

    def imposta_figura(
        self,
        vertici: List[int],
        chiusure: Optional[List[int]] = None,
        distanze: Optional[List[int]] = None,
        titolo: str = "",
        asse: Optional[int] = None
    ):
        """Imposta e disegna una configurazione geometrica sul cerchio."""
        self.numeri_vertici = [fuori90(v) for v in vertici]
        self.numeri_chiusura = [fuori90(c) for c in (chiusure or [])]
        self.distanze_figura = distanze or []
        self.titolo_figura = titolo
        self.asse_simmetria = asse
        self.update()

    def imposta_numeri_estratti(self, numeri: List[int], titolo: str = "Estratti"):
        """Imposta numeri estratti generici (es. da una ruota selezionata)."""
        self.numeri_vertici = [fuori90(n) for n in numeri]
        self.numeri_chiusura = []
        self.distanze_figura = []
        self.titolo_figura = titolo
        self.update()

    def pulisci(self):
        """Cancella la figura e la selezione manuale."""
        self.numeri_vertici.clear()
        self.numeri_chiusura.clear()
        self.distanze_figura.clear()
        self.titolo_figura = ""
        self.asse_simmetria = None
        self.numeri_selezionati_manuali.clear()
        self.update()
        self.selezione_cambiata.emit([])

    def toggle_orario(self):
        """Alterna progressione oraria / antioraria."""
        self.orario = not self.orario
        self.update()

    def get_angolo(self, n: int) -> float:
        """
        Calcola l'angolo in radianti per il numero n (1..90) con 90 a ore 12 (-pi/2).
        """
        val = fuori90(n)
        # 90 è al vertice (indice 0 in senso orario)
        offset = 0 if val == 90 else val
        step = (2 * math.pi) / 90.0

        if self.orario:
            angle = -math.pi / 2 + (offset * step)
        else:
            angle = -math.pi / 2 - (offset * step)
        return angle

    def get_punto_numero(self, n: int, raggio: float, cx: float, cy: float) -> QPointF:
        """Calcola coordinate cartesiane del numero sul cerchio."""
        ang = self.get_angolo(n)
        return QPointF(cx + raggio * math.cos(ang), cy + raggio * math.sin(ang))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        width = self.width()
        height = self.height()
        cx = width / 2.0
        cy = height / 2.0

        # Raggio cerchio principale
        dim = min(width, height)
        r_cerchio = (dim / 2.0) - 42.0
        if r_cerchio < 80:
            r_cerchio = 80

        # 1. Sfondo del widget
        painter.fillRect(self.rect(), self.colore_sfondo)

        # 2. Cerchio/Corona circolare
        pen_anello = QPen(self.colore_anello, 2.0)
        painter.setPen(pen_anello)
        painter.setBrush(QBrush(QColor("#25252e")))
        painter.drawEllipse(QPointF(cx, cy), r_cerchio, r_cerchio)

        # Cerchio interno leggero (guida visiva)
        pen_inner = QPen(QColor("#2f2f3d"), 1.0, Qt.PenStyle.DashLine)
        painter.setPen(pen_inner)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), r_cerchio * 0.7, r_cerchio * 0.7)

        # 3. Asse di simmetria (se presente)
        if self.asse_simmetria:
            p_asse1 = self.get_punto_numero(self.asse_simmetria, r_cerchio, cx, cy)
            p_asse2 = self.get_punto_numero(diametrale(self.asse_simmetria), r_cerchio, cx, cy)
            pen_asse = QPen(QColor("#ff4081"), 1.5, Qt.PenStyle.DashDotLine)
            painter.setPen(pen_asse)
            painter.drawLine(p_asse1, p_asse2)

        # 4. Disegno della figura ciclometrica (poligono o corde)
        vertici_totali = list(self.numeri_vertici)
        if not vertici_totali and self.numeri_selezionati_manuali:
            vertici_totali = sorted(list(self.numeri_selezionati_manuali))

        if len(vertici_totali) >= 2:
            # Poligono di riempimento se >= 3 vertici
            if len(vertici_totali) >= 3:
                poly_path = QPainterPath()
                p0 = self.get_punto_numero(vertici_totali[0], r_cerchio, cx, cy)
                poly_path.moveTo(p0)
                for v in vertici_totali[1:]:
                    poly_path.lineTo(self.get_punto_numero(v, r_cerchio, cx, cy))
                poly_path.closeSubpath()
                painter.fillPath(poly_path, QBrush(self.colore_fill_poligono))

            # Disegno corde tra tutti i vertici o perimetro
            pen_corda = QPen(self.colore_corde, 2.0)
            painter.setPen(pen_corda)
            for i in range(len(vertici_totali)):
                v1 = vertici_totali[i]
                v2 = vertici_totali[(i + 1) % len(vertici_totali)]
                pt1 = self.get_punto_numero(v1, r_cerchio, cx, cy)
                pt2 = self.get_punto_numero(v2, r_cerchio, cx, cy)
                painter.drawLine(pt1, pt2)

                # Disegna etichetta distanza a metà corda
                d_cicl = distanza_ciclometrica(v1, v2)
                mid_x = (pt1.x() + pt2.x()) / 2.0
                mid_y = (pt1.y() + pt2.y()) / 2.0
                self._disegna_badge_distanza(painter, mid_x, mid_y, d_cicl)

        # 5. Linee verso i numeri di chiusura (tratteggiate in arancio)
        if self.numeri_chiusura and vertici_totali:
            pen_chius = QPen(self.colore_chiusura, 1.8, Qt.PenStyle.DashLine)
            painter.setPen(pen_chius)
            for ch in self.numeri_chiusura:
                pt_ch = self.get_punto_numero(ch, r_cerchio, cx, cy)
                # Collega al vertice più vicino
                for v in vertici_totali[:2]:
                    pt_v = self.get_punto_numero(v, r_cerchio, cx, cy)
                    painter.drawLine(pt_v, pt_ch)

        # 6. Disegno dei 90 numeri e tacche
        font_num = QFont("SansSerif", 7)
        font_major = QFont("SansSerif", 8, QFont.Weight.Bold)
        painter.setFont(font_num)

        r_testo = r_cerchio + 16.0
        r_tacche_ext = r_cerchio + 4.0
        r_tacche_int = r_cerchio - 4.0

        for n in range(1, 91):
            ang = self.get_angolo(n)
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)

            pt_num = self.get_punto_numero(n, r_cerchio, cx, cy)
            pt_label = QPointF(cx + r_testo * cos_a, cy + r_testo * sin_a)

            is_vertice = n in vertici_totali
            is_chiusura = n in self.numeri_chiusura
            is_hover = (n == self.hovered_num)
            is_major = (n % 10 == 0) or (n == 90) or (n % 5 == 0)

            # Tacca radiale
            tacca_len = 7.0 if is_major else 4.0
            pt_t1 = QPointF(cx + (r_cerchio - tacca_len) * cos_a, cy + (r_cerchio - tacca_len) * sin_a)
            pt_t2 = QPointF(cx + (r_cerchio + tacca_len) * cos_a, cy + (r_cerchio + tacca_len) * sin_a)

            tacca_pen = QPen(QColor("#616175") if not is_major else QColor("#9e9eb0"), 1.0)
            painter.setPen(tacca_pen)
            painter.drawLine(pt_t1, pt_t2)

            # Evidenziazione punto
            if is_vertice:
                painter.setPen(QPen(QColor("#ffffff"), 1.5))
                painter.setBrush(QBrush(self.colore_vertici))
                painter.drawEllipse(pt_num, 6.0, 6.0)
            elif is_chiusura:
                painter.setPen(QPen(QColor("#ffffff"), 1.5))
                painter.setBrush(QBrush(self.colore_chiusura))
                painter.drawEllipse(pt_num, 6.0, 6.0)
            elif is_hover:
                painter.setPen(QPen(QColor("#ffffff"), 1.0))
                painter.setBrush(QBrush(self.colore_hover))
                painter.drawEllipse(pt_num, 5.0, 5.0)

            # Testo etichetta numero
            if is_vertice:
                painter.setPen(self.colore_vertici)
                painter.setFont(font_major)
            elif is_chiusura:
                painter.setPen(self.colore_chiusura)
                painter.setFont(font_major)
            elif is_hover:
                painter.setPen(self.colore_hover)
                painter.setFont(font_major)
            elif is_major:
                painter.setPen(QColor("#ffffff"))
                painter.setFont(font_major)
            else:
                painter.setPen(self.colore_testo)
                painter.setFont(font_num)

            rect_lbl = QRectF(pt_label.x() - 11, pt_label.y() - 8, 22, 16)
            painter.drawText(rect_lbl, Qt.AlignmentFlag.AlignCenter, str(n))

        # 7. Titolo o Legenda centrale
        if self.titolo_figura:
            painter.setPen(QColor("#ffffff"))
            painter.setFont(QFont("SansSerif", 9, QFont.Weight.Bold))
            rect_titolo = QRectF(cx - 130, cy - 25, 260, 20)
            painter.drawText(rect_titolo, Qt.AlignmentFlag.AlignCenter, self.titolo_figura)

        # Informazioni sintetiche al centro
        info_str = f"Vertici: {len(vertici_totali)}"
        if self.numeri_chiusura:
            info_str += f" | Chiusure: {', '.join(str(c) for c in self.numeri_chiusura)}"
        painter.setPen(QColor("#90caf9"))
        painter.setFont(QFont("SansSerif", 8))
        rect_info = QRectF(cx - 130, cy - 2, 260, 20)
        painter.drawText(rect_info, Qt.AlignmentFlag.AlignCenter, info_str)

        # Indicatore senso
        senso_str = "Senso: Orario (90 in alto)" if self.orario else "Senso: Antiorario"
        painter.setPen(QColor("#757575"))
        painter.setFont(QFont("SansSerif", 7))
        rect_senso = QRectF(cx - 100, cy + 18, 200, 16)
        painter.drawText(rect_senso, Qt.AlignmentFlag.AlignCenter, senso_str)

    def _disegna_badge_distanza(self, painter: QPainter, x: float, y: float, dist: int):
        """Disegna un piccolo badge con il valore della distanza ciclometrica sulla corda."""
        badge_rect = QRectF(x - 11, y - 9, 22, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 26, 210)))
        painter.drawRoundedRect(badge_rect, 4, 4)

        painter.setPen(QPen(QColor("#00e676"), 1.0))
        painter.drawRoundedRect(badge_rect, 4, 4)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("SansSerif", 7, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, str(dist))

    def _trova_numero_vicino(self, pos: QPointF) -> Optional[int]:
        """Identifica se il mouse si trova nelle vicinanze di un numero del cerchio."""
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        r_cerchio = (min(self.width(), self.height()) / 2.0) - 42.0
        if r_cerchio < 80:
            r_cerchio = 80

        dx = pos.x() - cx
        dy = pos.y() - cy
        dist_centro = math.sqrt(dx * dx + dy * dy)

        # Se siamo vicini alla corona (distanza tra r_cerchio - 18 e r_cerchio + 28)
        if (r_cerchio - 18) <= dist_centro <= (r_cerchio + 28):
            ang = math.atan2(dy, dx)
            # Normalizza rispetto all'angolo di inizio (-pi/2)
            if self.orario:
                diff_ang = ang - (-math.pi / 2)
            else:
                diff_ang = (-math.pi / 2) - ang

            diff_ang = diff_ang % (2 * math.pi)
            step = (2 * math.pi) / 90.0
            idx = round(diff_ang / step) % 90
            return 90 if idx == 0 else idx

        return None

    def mouseMoveEvent(self, event):
        pos = event.position() if hasattr(event, "position") else event.pos()
        num = self._trova_numero_vicino(pos)

        if num != self.hovered_num:
            self.hovered_num = num
            if num is not None:
                # Mostra tooltip dettagliato con tutti i valori matematici del numero
                tt = (
                    f"Numero {num}\n"
                    f"--------------------\n"
                    f"Figura: {figura(num)}\n"
                    f"Cadenza: {cadenza(num)}\n"
                    f"Decina: {decina(num)}\n"
                    f"Vertibile: {vertibile(num)}\n"
                    f"Diametrale: {diametrale(num)}\n"
                    f"Diametrale in Decina: {diametrale_in_decina(num)}\n"
                    f"Complemento a 90: {complemento_90(num)}\n"
                    f"Complemento a 91: {complemento_91(num)}"
                )
                self.setToolTip(tt)
            else:
                self.setToolTip("")
            self.update()

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position() if hasattr(event, "position") else event.pos()
            num = self._trova_numero_vicino(pos)
            if num:
                if num in self.numeri_selezionati_manuali:
                    self.numeri_selezionati_manuali.remove(num)
                else:
                    self.numeri_selezionati_manuali.add(num)

                self.numero_selezionato.emit(num)
                self.selezione_cambiata.emit(sorted(list(self.numeri_selezionati_manuali)))
                self.update()

        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_toggle = menu.addAction("Inverti Senso (Orario/Antiorario)")
        act_clear = menu.addAction("Cancella Selezione")
        act_export = menu.addAction("Esporta Immagine Cerchio (PNG)...")

        action = menu.exec(self.mapToGlobal(event.pos()))
        if action == act_toggle:
            self.toggle_orario()
        elif action == act_clear:
            self.pulisci()
        elif action == act_export:
            self.esporta_immagine()

    def esporta_immagine(self):
        """Salva l'immagine del cerchio ciclometrico corrente in formato PNG."""
        path, _ = QFileDialog.getSaveFileName(self, "Esporta Cerchio Ciclometrico", "cerchio_ciclometrico.png", "Immagini PNG (*.png)")
        if path:
            pixmap = self.grab()
            if pixmap.save(path, "PNG"):
                QMessageBox.information(self, "Esportazione Riuscita", f"Immagine salvata in:\n{path}")
            else:
                QMessageBox.critical(self, "Errore", "Impossibile salvare l'immagine.")
