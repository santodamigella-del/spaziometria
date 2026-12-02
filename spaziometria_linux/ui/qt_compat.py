"""
ui/qt_compat.py
Compatibilità trasparente tra PyQt6 e PySide6.
"""

try:
    from PyQt6 import QtCore, QtGui, QtWidgets
    from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSignal as Signal, pyqtSlot as Slot, QTimer, QDate
    from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPainterPath, QAction
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QGridLayout, QTabWidget, QLabel, QPushButton, QComboBox, QSpinBox,
        QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
        QCheckBox, QFileDialog, QMessageBox, QSplitter, QProgressBar,
        QStatusBar, QToolBar, QTextEdit, QScrollArea, QFrame, QMenu,
        QDateEdit, QDialog, QDialogButtonBox, QListWidget, QListWidgetItem,
        QDoubleSpinBox, QPlainTextEdit
    )
    QT_LIB = "PyQt6"
except ImportError:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import Qt, QPointF, QRectF, Signal, Slot, QTimer, QDate
    from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPainterPath, QAction
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QGridLayout, QTabWidget, QLabel, QPushButton, QComboBox, QSpinBox,
        QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox,
        QCheckBox, QFileDialog, QMessageBox, QSplitter, QProgressBar,
        QStatusBar, QToolBar, QTextEdit, QScrollArea, QFrame, QMenu,
        QDateEdit, QDialog, QDialogButtonBox, QListWidget, QListWidgetItem,
        QDoubleSpinBox, QPlainTextEdit
    )
    QT_LIB = "PySide6"
