from PySide6.QtGui import QPalette, QColor, QFont
from PySide6.QtWidgets import QApplication


def uygula_koyu_tema(uygulama: QApplication) -> None:
    arka_plan = QColor("#37404f")
    yuzey = QColor("#404a5a")
    yuzey_alt = QColor("#3a4454")
    kenar = QColor("#5b6780")
    metin = QColor("#f5f7fa")
    pasif_metin = QColor("#c7ceda")
    vurg = QColor("#6ea6ff")
    vurg2 = QColor("#5cc3aa")

    palet = QPalette()
    palet.setColor(QPalette.Window, arka_plan)
    palet.setColor(QPalette.WindowText, metin)
    palet.setColor(QPalette.Base, yuzey_alt)
    palet.setColor(QPalette.AlternateBase, QColor("#354052"))
    palet.setColor(QPalette.ToolTipBase, yuzey)
    palet.setColor(QPalette.ToolTipText, QColor("#1f232b"))
    palet.setColor(QPalette.Text, metin)
    palet.setColor(QPalette.Button, yuzey)
    palet.setColor(QPalette.ButtonText, metin)
    palet.setColor(QPalette.Highlight, vurg)
    palet.setColor(QPalette.HighlightedText, QColor("#0c1118"))
    palet.setColor(QPalette.PlaceholderText, pasif_metin)
    uygulama.setPalette(palet)
    uygulama.setFont(QFont("Segoe UI", 10))

    qss = f"""
    QWidget {{ background: {arka_plan.name()}; color: {metin.name()}; }}
    QMainWindow, QDialog {{ background: {arka_plan.name()}; }}

    QPushButton {{
        background: {yuzey.name()};
        border: 1px solid {kenar.name()};
        border-radius: 10px;
        padding: 6px 8px;
    }}
    QPushButton:hover {{ border-color: {vurg.name()}; }}
    QPushButton:pressed {{ background: {yuzey_alt.name()}; }}
    QPushButton:disabled {{ color: {pasif_metin.name()}; background: #3b465a; }}

    QToolButton {{
        background: {yuzey.name()};
        border: 1px solid {kenar.name()};
        border-radius: 10px; padding: 4px;
    }}
    QToolButton:hover {{ border-color: {vurg.name()}; }}

    QLineEdit {{
        background: {yuzey_alt.name()};
        border: 1px solid {kenar.name()};
        border-radius: 10px;
        padding: 6px 10px;
        selection-background-color: {vurg.name()};
        selection-color: #0c1118;
    }}
    QLineEdit:focus {{ border-color: {vurg.name()}; background: #3f4a5d; }}
    QLineEdit::placeholder {{ color: {pasif_metin.name()}; }}

    QTableView {{
        background: #333d4d;
        alternate-background-color: #374154;
        gridline-color: {kenar.name()};
        selection-background-color: {vurg.name()};
        selection-color: #0c1118;
        border: 1px solid {kenar.name()};
        border-radius: 10px;
    }}
    QTableView::viewport {{ background: #333d4d; }}
    QTableView::item {{ color: {metin.name()}; padding: 2px 6px; }}

    QHeaderView {{ background: {yuzey_alt.name()}; }}
    QHeaderView::section {{
        background: {yuzey_alt.name()};
        border: 1px solid {kenar.name()};
        color: {metin.name()};
        padding: 5px 8px; font-weight: 600;
    }}
    QHeaderView::section:horizontal {{ background: {yuzey_alt.name()}; }}
    QHeaderView::section:vertical   {{ background: {yuzey_alt.name()}; }}
    QTableCornerButton::section {{
        background: {yuzey_alt.name()};
        border: 1px solid {kenar.name()};
    }}

    QSlider::groove:horizontal {{
        height: 4px; background: {kenar.name()};
        border-radius: 2px; margin: 0 6px;
    }}
    QSlider::sub-page:horizontal {{ background: {vurg.name()}; border-radius: 2px; }}
    QSlider::add-page:horizontal {{ background: #4a5873; border-radius: 2px; }}
    QSlider::handle:horizontal {{
        width: 14px; height: 14px;
        background: {metin.name()};
        border: 2px solid {arka_plan.name()};
        border-radius: 7px; margin: -6px 0;
    }}
    QSlider::handle:horizontal:hover {{ background: {vurg2.name()}; }}

    QScrollBar:vertical, QScrollBar:horizontal {{
        background: #3a4558; width: 12px; height: 12px; margin: 2px; border-radius: 6px;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: #6a7993; min-height: 24px; min-width: 24px; border-radius: 6px;
    }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
        background: #8091ae;
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{ background: transparent; width: 0; height: 0; }}

    QStatusBar, QStatusBar#durum_cubugu {{
        background: {yuzey_alt.name()};
        border-top: 1px solid {kenar.name()};
        color: {metin.name()};
    }}
    QStatusBar::item {{ border: none; }}
    QStatusBar QLabel {{
        background: {yuzey.name()};
        border: 1px solid {kenar.name()};
        border-radius: 12px; padding: 3px 10px; margin: 2px 4px; color: {metin.name()};
        font-weight: 600;
    }}

    QTabBar::tab {{
        background: {yuzey_alt.name()};
        color: {metin.name()};
        border: 1px solid {kenar.name()};
        border-top-left-radius: 8px; border-top-right-radius: 8px;
        padding: 6px 10px; margin-right: 2px;
    }}
    QTabBar::tab:selected {{ background: {yuzey.name()}; }}
    QTabWidget::pane {{ border: 1px solid {kenar.name()}; top: -1px; }}

    QWidget#ayrinti_paneli {{
        background: {yuzey.name()};
        border: 1px solid {kenar.name()};
        border-radius: 14px; padding: 8px;
    }}
    QTextBrowser, QPlainTextEdit {{
        background: {yuzey_alt.name()};
        color: {metin.name()};
        border: 1px solid {kenar.name()};
        border-radius: 10px; padding: 10px 12px;
    }}
    QTextBrowser#ayrinti_gorunum, QPlainTextEdit#ayrinti_gorunum {{
        background: {yuzey_alt.name()};
    }}
    """
    uygulama.setStyleSheet(qss)
