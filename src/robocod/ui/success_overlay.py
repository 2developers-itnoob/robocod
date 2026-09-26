"""Oslavné okno po opravě systému: hvězdičky, XP, nová hodnost a pojmy."""

from __future__ import annotations

import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from robocod.ui import theme
from robocod.ui.widgets import Hvezdy, Karta


class OknoUspechu(QWidget):
    dalsi = Signal()
    zpet_na_mapu = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.hide()
        vnejsi = QVBoxLayout(self)
        vnejsi.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.karta = Karta()
        self.karta.setFixedWidth(480)
        self.karta.setStyleSheet(f"QFrame#karta {{ border: 1px solid {theme.AZUROVA}; }}")
        vnejsi.addWidget(self.karta, 0, Qt.AlignmentFlag.AlignCenter)
        rozlozeni = self.karta.rozlozeni
        rozlozeni.setContentsMargins(30, 26, 30, 24)
        rozlozeni.setSpacing(12)

        self.nadpis = QLabel()
        self.nadpis.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.nadpis.setStyleSheet(f"font-size: 20pt; font-weight: 800; color: {theme.AZUROVA};")
        rozlozeni.addWidget(self.nadpis)

        self.hvezdy = Hvezdy(44)
        rozlozeni.addWidget(self.hvezdy, 0, Qt.AlignmentFlag.AlignCenter)

        self.xp = QLabel()
        self.xp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.xp.setStyleSheet(f"font-size: 15pt; font-weight: 700; color: {theme.ZELENA};")
        rozlozeni.addWidget(self.xp)

        self.detaily = QLabel()
        self.detaily.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detaily.setWordWrap(True)
        self.detaily.setTextFormat(Qt.TextFormat.RichText)
        rozlozeni.addWidget(self.detaily)

        tlacitka = QHBoxLayout()
        tlacitka.setSpacing(10)
        self.tlacitko_zustat = QPushButton("Zůstat tady")
        self.tlacitko_zustat.clicked.connect(self.hide)
        self.tlacitko_dalsi = QPushButton("Další úkol ▶")
        self.tlacitko_dalsi.setObjectName("primarni")
        self.tlacitko_dalsi.clicked.connect(self._dalsi)
        tlacitka.addWidget(self.tlacitko_zustat)
        tlacitka.addWidget(self.tlacitko_dalsi)
        rozlozeni.addLayout(tlacitka)
        self._ma_dalsi = True

    def ukaz(
        self,
        jen_bonus: bool,
        hvezdy: set[int],
        nove_hvezdy: list[int],
        xp: int,
        nova_hodnost: str | None,
        nove_pojmy: list[str],
        hotova_paluba: str | None,
        ma_dalsi: bool,
        bonus_ceka: bool,
    ) -> None:
        self.nadpis.setText("Bonus splněn!" if jen_bonus else "Systém opraven!")
        self.hvezdy.nastav(hvezdy, nove_hvezdy)
        self.xp.setText(f"+{xp} XP")

        radky = []
        if hotova_paluba:
            radky.append(
                f'<p style="color:{theme.AZUROVA}; font-weight:700;">Paluba {html.escape(hotova_paluba)} je celá opravená!</p>'
            )
        if nova_hodnost:
            radky.append(
                f'<p style="color:{theme.HVEZDA}; font-size:13pt; font-weight:700;">Povýšení! Nová hodnost: {html.escape(nova_hodnost)}</p>'
            )
        if nove_pojmy:
            radky.append(
                f'<p style="color:{theme.TLUMENY};">Do Kodexu přibylo: '
                + ", ".join(f'<span style="color:{theme.TEXT}">{html.escape(p)}</span>' for p in nove_pojmy)
                + "</p>"
            )
        if not jen_bonus and 2 not in hvezdy:
            radky.append(f'<p style="color:{theme.TLUMENY};">Hvězdička za řešení bez nápovědy tentokrát nebyla.</p>')
        self.detaily.setText("".join(radky))
        self.detaily.setVisible(bool(radky))

        self._ma_dalsi = ma_dalsi
        self.tlacitko_dalsi.setText("Další úkol ▶" if ma_dalsi else "Zpět na mapu lodi")
        self.tlacitko_zustat.setText("Zkusit bonus ★" if bonus_ceka else "Zůstat tady")

        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.tlacitko_dalsi.setFocus()

    def _dalsi(self) -> None:
        self.hide()
        if self._ma_dalsi:
            self.dalsi.emit()
        else:
            self.zpet_na_mapu.emit()

    def keyPressEvent(self, udalost) -> None:
        if udalost.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(udalost)

    def paintEvent(self, udalost) -> None:
        malir = QPainter(self)
        malir.fillRect(self.rect(), QColor(4, 7, 18, 200))
        malir.end()
