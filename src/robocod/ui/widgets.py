"""Drobné sdílené prvky rozhraní."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from robocod.ui import theme
from robocod.ui.kresby import cesta_hvezdy


class Karta(QFrame):
    """Panel se zaoblenými rohy a volitelným nadpisem."""

    def __init__(self, nadpis: str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("karta")
        self.rozlozeni = QVBoxLayout(self)
        self.rozlozeni.setContentsMargins(16, 14, 16, 14)
        self.rozlozeni.setSpacing(8)
        self.nadpis: QLabel | None = None
        if nadpis:
            self.nadpis = QLabel(nadpis.upper())
            self.nadpis.setObjectName("nadpisKarty")
            self.rozlozeni.addWidget(self.nadpis)


def bohaty_popisek(text: str = "") -> QLabel:
    popisek = QLabel(text)
    popisek.setTextFormat(Qt.TextFormat.RichText)
    popisek.setWordWrap(True)
    popisek.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    popisek.setTextInteractionFlags(
        Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.LinksAccessibleByMouse
    )
    # Ignored: šířku určuje sloupec, ne obsah – dlouhý text se zalomí místo roztažení panelu.
    popisek.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)
    popisek.setMinimumWidth(50)
    return popisek


class Hvezdy(QWidget):
    """Tři hvězdičky; získané jsou zlaté. Nové hvězdy umí animovaně „naskočit“."""

    def __init__(self, velikost: int = 18, parent: QWidget | None = None):
        super().__init__(parent)
        self._velikost = velikost
        self._ziskane: set[int] = set()
        self._animovane: list[int] = []
        self._krok = 0
        self._casovac = QTimer(self)
        self._casovac.setInterval(16)
        self._casovac.timeout.connect(self._dalsi_krok)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(int(self._velikost * 3.4), int(self._velikost * 1.2))

    def nastav(self, ziskane: set[int], animovat: list[int] | None = None) -> None:
        self._ziskane = set(ziskane)
        self._animovane = list(animovat or [])
        self._krok = 0
        if self._animovane:
            self._casovac.start()
        self.update()

    def _dalsi_krok(self) -> None:
        self._krok += 1
        if self._krok > 30 + 18 * len(self._animovane):
            self._casovac.stop()
            self._animovane = []
        self.update()

    def _meritko(self, hvezda: int) -> float:
        if hvezda not in self._animovane:
            return 1.0
        start = self._animovane.index(hvezda) * 18
        t = (self._krok - start) / 22
        if t <= 0:
            return 0.0
        if t >= 1:
            return 1.0
        # naroste do 130 % a pak se usadí na 100 %
        return t / 0.6 * 1.3 if t < 0.6 else 1.3 - 0.3 * (t - 0.6) / 0.4

    def paintEvent(self, udalost) -> None:
        malir = QPainter(self)
        malir.setRenderHint(QPainter.RenderHint.Antialiasing)
        krok = self.width() / 3
        for index, hvezda in enumerate((1, 2, 3)):
            stred = QPointF(krok * (index + 0.5), self.height() / 2)
            polomer = self._velikost / 2
            if hvezda in self._ziskane and (meritko := self._meritko(hvezda)) > 0:
                malir.setPen(QPen(QColor("#b8860b"), 1))
                malir.setBrush(QColor(theme.HVEZDA))
                malir.drawPath(cesta_hvezdy(stred, polomer * meritko))
            else:
                malir.setPen(QPen(QColor("#3a4574"), 1.4))
                malir.setBrush(QColor("#161e3d"))
                malir.drawPath(cesta_hvezdy(stred, polomer))
        malir.end()


class KlikaciKarta(QFrame):
    klik = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("karta")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, udalost) -> None:
        if udalost.button() == Qt.MouseButton.LeftButton and self.rect().contains(udalost.position().toPoint()):
            self.klik.emit()
        super().mouseReleaseEvent(udalost)


class Legenda(QWidget):
    """Vysvětlivky barev nad editorem."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        rozlozeni = QHBoxLayout(self)
        rozlozeni.setContentsMargins(0, 0, 0, 0)
        rozlozeni.setSpacing(12)
        for druh, nazev, popis in theme.LEGENDA:
            barva = theme.BARVY_KODU[druh]
            styl = "text-decoration: underline;" if druh == "nezname" else ""
            popisek = QLabel(f'<span style="color:{barva}; font-size:13pt;">●</span> '
                             f'<span style="color:{theme.TLUMENY}; {styl}">{nazev}</span>')
            popisek.setToolTip(popis)
            rozlozeni.addWidget(popisek)
        rozlozeni.addStretch()


def vycisti_rozlozeni(rozlozeni) -> None:
    """Odebere všechny prvky. Skryje je hned, aby staré a nové nebyly vidět naráz."""
    while rozlozeni.count():
        polozka = rozlozeni.takeAt(0)
        if widget := polozka.widget():
            widget.hide()
            widget.deleteLater()


def vodorovna_cara() -> QFrame:
    cara = QFrame()
    cara.setFixedHeight(1)
    cara.setStyleSheet(f"background: {theme.OKRAJ};")
    return cara
