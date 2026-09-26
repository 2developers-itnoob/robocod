"""Barvy, písma a styly celé hry."""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase

from robocod.engine import names

POZADI = "#0a0f1f"
PANEL = "#111831"
PANEL_SVETLY = "#18213f"
OKRAJ = "#26315a"
TEXT = "#e7ecff"
TLUMENY = "#8b95bd"
AZUROVA = "#3fe0ff"
ORANZOVA = "#ffb454"
ZELENA = "#4ade80"
CERVENA = "#ff5c7a"
ZLUTA = "#ffd166"
HVEZDA = "#ffd84d"
FIALOVA = "#c792ea"
POZADI_KODU = "#0d1328"

BARVY_KODU = {
    names.PYTHON: ORANZOVA,
    names.METODA: ORANZOVA,
    names.TVOJE: AZUROVA,
    names.NEZNAME: CERVENA,
    names.TEXT: "#b5e48c",
    names.CISLO: FIALOVA,
    names.KOMENTAR: "#6b769f",
    names.OPERATOR: "#aab4dc",
}

LEGENDA = [
    (names.PYTHON, "Slova Pythonu", "Slova, která vymysleli autoři Pythonu (print, if, input…). Píšou se vždycky stejně."),
    (names.TVOJE, "Tvoje jména", "Jména, která vymýšlíš ty. Python jim nerozumí, jen si pod nimi pamatuje hodnoty."),
    (names.TEXT, "Text", "Text v uvozovkách. Python ho nečte jako kód."),
    (names.CISLO, "Čísla", "Celá čísla (4) a desetinná čísla s tečkou (7.5)."),
    (names.KOMENTAR, "Komentáře", "Poznámky pro lidi za znakem #. Python je přeskočí."),
    (names.NEZNAME, "Neznámé jméno", "Jméno, které v programu nikde nevzniklo – překlep, nebo chybí uvozovky."),
]

_PISMA_KODU = ["Cascadia Mono", "Consolas", "JetBrains Mono", "DejaVu Sans Mono", "Menlo", "Liberation Mono"]


def pismo_kodu(velikost: float = 12) -> QFont:
    dostupna = set(QFontDatabase.families())
    for rodina in _PISMA_KODU:
        if rodina in dostupna:
            pismo = QFont(rodina)
            break
    else:
        pismo = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    pismo.setPointSizeF(velikost)
    pismo.setStyleHint(QFont.StyleHint.Monospace)
    return pismo


def rodina_pisma_kodu() -> str:
    return pismo_kodu().family()


def barva(hex_barva: str, pruhlednost: int = 255) -> QColor:
    vysledek = QColor(hex_barva)
    vysledek.setAlpha(pruhlednost)
    return vysledek


STYL = f"""
QWidget {{
    background: {POZADI};
    color: {TEXT};
    font-size: 10.5pt;
}}
QToolTip {{
    background: {PANEL_SVETLY};
    color: {TEXT};
    border: 1px solid {OKRAJ};
    padding: 6px;
}}
QFrame#karta {{
    background: {PANEL};
    border: 1px solid {OKRAJ};
    border-radius: 12px;
}}
QFrame#karta QLabel, QFrame#karta QWidget#prusvitny {{
    background: transparent;
}}
QLabel#nadpisKarty {{
    color: {TLUMENY};
    font-size: 9pt;
    font-weight: 600;
    letter-spacing: 1.5px;
    background: transparent;
}}
QLabel#titulek {{
    font-size: 15pt;
    font-weight: 700;
}}
QLabel#tlumeny {{
    color: {TLUMENY};
}}
QPushButton {{
    background: {PANEL_SVETLY};
    color: {TEXT};
    border: 1px solid {OKRAJ};
    border-radius: 8px;
    padding: 7px 14px;
}}
QPushButton:hover {{
    border-color: {AZUROVA};
}}
QPushButton:disabled {{
    color: #56608a;
    border-color: #1c2446;
}}
QPushButton#primarni {{
    background: {AZUROVA};
    color: #04121a;
    border: none;
    font-weight: 700;
    padding: 9px 22px;
}}
QPushButton#primarni:hover {{
    background: #7aeaff;
}}
QPushButton#primarni:disabled {{
    background: #2a5a66;
    color: #0b1e25;
}}
QPushButton#odkaz {{
    background: transparent;
    border: none;
    color: {AZUROVA};
    padding: 4px 6px;
}}
QPushButton#odkaz:hover {{
    color: #9bf0ff;
}}
QToolButton {{
    background: {PANEL_SVETLY};
    border: 1px solid {OKRAJ};
    border-radius: 8px;
    padding: 6px 10px;
}}
QLineEdit {{
    background: {POZADI_KODU};
    border: 1px solid {OKRAJ};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: #2b4a8a;
}}
QLineEdit:focus {{
    border-color: {AZUROVA};
}}
QPlainTextEdit, QTextBrowser {{
    background: {POZADI_KODU};
    border: 1px solid {OKRAJ};
    border-radius: 10px;
    selection-background-color: #2b4a8a;
}}
QTableWidget {{
    background: {POZADI_KODU};
    border: 1px solid {OKRAJ};
    border-radius: 10px;
    gridline-color: {OKRAJ};
}}
QHeaderView::section {{
    background: {PANEL};
    color: {TLUMENY};
    border: none;
    border-bottom: 1px solid {OKRAJ};
    padding: 5px;
}}
QListWidget {{
    background: {PANEL};
    border: 1px solid {OKRAJ};
    border-radius: 10px;
    padding: 4px;
}}
QListWidget::item {{
    padding: 8px;
    border-radius: 6px;
}}
QListWidget::item:selected {{
    background: {PANEL_SVETLY};
    color: {AZUROVA};
}}
QProgressBar {{
    background: {PANEL_SVETLY};
    border: none;
    border-radius: 5px;
    height: 10px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {AZUROVA}, stop:1 {ZELENA});
    border-radius: 5px;
}}
QScrollArea {{
    border: none;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {OKRAJ};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {OKRAJ};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
    border: none;
    width: 0;
    height: 0;
}}
QSplitter::handle {{
    background: {POZADI};
}}
QMenu {{
    background: {PANEL};
    border: 1px solid {OKRAJ};
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 20px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background: {PANEL_SVETLY};
}}
QMessageBox, QDialog {{
    background: {PANEL};
}}
"""
