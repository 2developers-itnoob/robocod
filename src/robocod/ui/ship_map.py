"""Mapa lodi Orion: každá paluba je jedna kapitola.

Vyřešené úlohy rozsvěcují paluby, robot RC-7 stojí u paluby, na které
hráč právě je, a za lodí hoří motory tím víc, čím dál hráč je.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from robocod.engine import progress
from robocod.ui import theme
from robocod.ui.kresby import nakresli_robota, nakresli_zamek


@dataclass
class InfoPaluby:
    id: str
    poradi: int
    nazev: str
    stav: str
    vyreseno: int
    celkem: int


class MapaLodi(QWidget):
    paluba_zvolena = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._paluby: list[InfoPaluby] = []
        self._vybrana: str | None = None
        self._aktualni: str | None = None
        self._pod_mysi: int | None = None
        self._podil_hotovo = 0.0

        nahoda = random.Random(7)
        self._hvezdy = [
            (nahoda.random(), nahoda.random(), nahoda.uniform(0.6, 2.2), nahoda.uniform(0.004, 0.03), nahoda.uniform(0, 6.3))
            for _ in range(170)
        ]
        self._hodiny = QElapsedTimer()
        self._hodiny.start()
        self._casovac = QTimer(self)
        self._casovac.setInterval(50)
        self._casovac.timeout.connect(self.update)
        self._animace = True

    # ------------------------------------------------------------ data

    def nastav_paluby(self, paluby: list[InfoPaluby], vybrana: str | None, aktualni: str | None) -> None:
        self._paluby = paluby
        self._vybrana = vybrana
        self._aktualni = aktualni
        celkem = sum(p.celkem for p in paluby) or 1
        self._podil_hotovo = sum(p.vyreseno for p in paluby) / celkem
        self.update()

    def nastav_animace(self, zapnuto: bool) -> None:
        self._animace = zapnuto
        self._aktualizuj_casovac()
        self.update()

    def showEvent(self, udalost) -> None:
        super().showEvent(udalost)
        self._aktualizuj_casovac()

    def hideEvent(self, udalost) -> None:
        super().hideEvent(udalost)
        self._casovac.stop()

    def _aktualizuj_casovac(self) -> None:
        if self._animace and self.isVisible():
            self._casovac.start()
        else:
            self._casovac.stop()

    def _cas(self) -> float:
        return self._hodiny.elapsed() / 1000.0 if self._animace else 1.0

    # ------------------------------------------------------------ geometrie

    def _trup(self) -> tuple[QRectF, float]:
        sirka, vyska = self.width(), self.height()
        sirka_lode = sirka * 0.86
        # křídla sahají 0.82 výšky trupu od středu, musí se vejít do widgetu
        vyska_lode = min(vyska * 0.54, sirka_lode * 0.3)
        lod = QRectF(sirka * 0.06, vyska * 0.53 - vyska_lode / 2, sirka_lode, vyska_lode)
        return lod, vyska_lode

    def _obdelniky_palub(self) -> list[QRectF]:
        lod, vyska_lode = self._trup()
        pocet = max(1, len(self._paluby))
        od = lod.left() + lod.width() * 0.17
        do = lod.left() + lod.width() * 0.91
        mezera = lod.width() * 0.012
        sirka = (do - od - mezera * (pocet - 1)) / pocet
        vyska = vyska_lode * 0.6
        nahore = lod.center().y() - vyska / 2
        return [QRectF(od + i * (sirka + mezera), nahore, sirka, vyska) for i in range(pocet)]

    # ------------------------------------------------------------ myš

    def _index_na(self, bod: QPointF) -> int | None:
        for index, obdelnik in enumerate(self._obdelniky_palub()):
            if obdelnik.contains(bod):
                return index
        return None

    def _lze_otevrit(self, index: int | None) -> bool:
        return index is not None and self._paluby[index].stav not in (progress.ZAMCENA, progress.PRIPRAVUJEME)

    def mouseMoveEvent(self, udalost) -> None:
        index = self._index_na(udalost.position())
        if index != self._pod_mysi:
            self._pod_mysi = index
            self.update()
        if self._lze_otevrit(index):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip("")
        else:
            self.unsetCursor()
            if index is not None:
                paluba = self._paluby[index]
                self.setToolTip(
                    "Tahle paluba se teprve staví." if paluba.stav == progress.PRIPRAVUJEME
                    else "Zamčeno – nejdřív oprav předchozí paluby."
                )

    def leaveEvent(self, udalost) -> None:
        self._pod_mysi = None
        self.update()

    def mousePressEvent(self, udalost) -> None:
        index = self._index_na(udalost.position())
        if udalost.button() == Qt.MouseButton.LeftButton and index is not None:
            self.paluba_zvolena.emit(self._paluby[index].id)

    # ------------------------------------------------------------ kreslení

    def paintEvent(self, udalost) -> None:
        malir = QPainter(self)
        malir.setRenderHint(QPainter.RenderHint.Antialiasing)
        cas = self._cas()
        self._kresli_vesmir(malir, cas)
        self._kresli_motory(malir, cas)
        self._kresli_trup(malir)
        for index, (paluba, obdelnik) in enumerate(zip(self._paluby, self._obdelniky_palub())):
            self._kresli_palubu(malir, paluba, obdelnik, index == self._pod_mysi, cas)
        self._kresli_robota(malir, cas)
        malir.end()

    def _kresli_vesmir(self, malir: QPainter, cas: float) -> None:
        prechod = QLinearGradient(0, 0, 0, self.height())
        prechod.setColorAt(0, QColor("#070b19"))
        prechod.setColorAt(1, QColor("#0e1530"))
        malir.fillRect(self.rect(), prechod)

        mlhovina = QRadialGradient(QPointF(self.width() * 0.8, self.height() * 0.15), self.width() * 0.45)
        mlhovina.setColorAt(0, QColor(90, 60, 170, 55))
        mlhovina.setColorAt(1, QColor(0, 0, 0, 0))
        malir.fillRect(self.rect(), mlhovina)

        malir.setPen(Qt.PenStyle.NoPen)
        for x, y, velikost, rychlost, faze in self._hvezdy:
            px = ((x + cas * rychlost) % 1.0) * self.width()
            jas = 0.55 + 0.45 * math.sin(cas * 1.7 + faze)
            malir.setBrush(QColor(210, 225, 255, int(70 + 150 * jas * velikost / 2.2)))
            malir.drawEllipse(QPointF(px, y * self.height()), velikost * 0.6, velikost * 0.6)

    def _kresli_motory(self, malir: QPainter, cas: float) -> None:
        lod, vyska_lode = self._trup()
        sila = 0.25 + 0.75 * self._podil_hotovo
        for posun in (-0.2, 0.2):
            stred_y = lod.center().y() + vyska_lode * posun
            chveni = 1.0 + 0.08 * math.sin(cas * 23 + posun * 10) + 0.05 * math.sin(cas * 37)
            delka = lod.width() * 0.09 * sila * chveni
            zacatek = QPointF(lod.right() - lod.width() * 0.012, stred_y)
            plamen = QLinearGradient(zacatek, QPointF(zacatek.x() + delka, stred_y))
            plamen.setColorAt(0, QColor(255, 255, 255, 230))
            plamen.setColorAt(0.25, theme.barva(theme.AZUROVA, 220))
            plamen.setColorAt(1, QColor(63, 120, 255, 0))
            cesta = QPainterPath(zacatek + QPointF(0, -vyska_lode * 0.08))
            cesta.quadTo(QPointF(zacatek.x() + delka * 0.6, stred_y - vyska_lode * 0.05), QPointF(zacatek.x() + delka, stred_y))
            cesta.quadTo(QPointF(zacatek.x() + delka * 0.6, stred_y + vyska_lode * 0.05), zacatek + QPointF(0, vyska_lode * 0.08))
            cesta.closeSubpath()
            malir.setPen(Qt.PenStyle.NoPen)
            malir.setBrush(plamen)
            malir.drawPath(cesta)

    def _kresli_trup(self, malir: QPainter) -> None:
        lod, v = self._trup()
        l, r, c = lod.left(), lod.right(), lod.center().y()
        sirka = lod.width()

        # křídla
        malir.setPen(QPen(QColor("#33406e"), 1.5))
        malir.setBrush(QColor("#141c38"))
        for smer in (-1, 1):
            kridlo = QPainterPath(QPointF(l + sirka * 0.55, c + smer * v * 0.45))
            kridlo.lineTo(QPointF(l + sirka * 0.78, c + smer * v * 0.82))
            kridlo.lineTo(QPointF(l + sirka * 0.93, c + smer * v * 0.82))
            kridlo.lineTo(QPointF(l + sirka * 0.9, c + smer * v * 0.45))
            kridlo.closeSubpath()
            malir.drawPath(kridlo)

        # trup: špička vlevo, motory vpravo
        trup = QPainterPath(QPointF(l, c))
        trup.cubicTo(QPointF(l + sirka * 0.02, c - v * 0.42), QPointF(l + sirka * 0.1, c - v * 0.5), QPointF(l + sirka * 0.2, c - v * 0.5))
        trup.lineTo(QPointF(r - sirka * 0.03, c - v * 0.46))
        trup.quadTo(QPointF(r, c - v * 0.45), QPointF(r, c - v * 0.36))
        trup.lineTo(QPointF(r, c + v * 0.36))
        trup.quadTo(QPointF(r, c + v * 0.45), QPointF(r - sirka * 0.03, c + v * 0.46))
        trup.lineTo(QPointF(l + sirka * 0.2, c + v * 0.5))
        trup.cubicTo(QPointF(l + sirka * 0.1, c + v * 0.5), QPointF(l + sirka * 0.02, c + v * 0.42), QPointF(l, c))
        kov = QLinearGradient(0, c - v * 0.5, 0, c + v * 0.5)
        kov.setColorAt(0, QColor("#26315e"))
        kov.setColorAt(0.5, QColor("#1a2346"))
        kov.setColorAt(1, QColor("#111733"))
        malir.setPen(QPen(QColor("#3e4d85"), 2))
        malir.setBrush(QBrush(kov))
        malir.drawPath(trup)

        # kokpit
        okno = QPainterPath(QPointF(l + sirka * 0.025, c - v * 0.05))
        okno.quadTo(QPointF(l + sirka * 0.05, c - v * 0.33), QPointF(l + sirka * 0.13, c - v * 0.33))
        okno.lineTo(QPointF(l + sirka * 0.13, c - v * 0.05))
        okno.closeSubpath()
        sklo = QLinearGradient(l, c - v * 0.33, l + sirka * 0.13, c)
        sklo.setColorAt(0, theme.barva(theme.AZUROVA, 190))
        sklo.setColorAt(1, QColor(30, 60, 120, 120))
        malir.setPen(Qt.PenStyle.NoPen)
        malir.setBrush(sklo)
        malir.drawPath(okno)

        # nápis
        pismo = QFont(self.font())
        pismo.setPointSizeF(max(7.0, v * 0.07))
        pismo.setBold(True)
        pismo.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, max(2.0, v * 0.03))
        malir.setFont(pismo)
        malir.setPen(QColor(120, 140, 200, 110))
        malir.drawText(
            QRectF(l + sirka * 0.03, c + v * 0.1, sirka * 0.13, v * 0.3),
            Qt.AlignmentFlag.AlignCenter,
            "ORION",
        )

    def _kresli_palubu(self, malir: QPainter, paluba: InfoPaluby, obdelnik: QRectF, pod_mysi: bool, cas: float) -> None:
        stav = paluba.stav
        polomer = min(obdelnik.width(), obdelnik.height()) * 0.1
        tlumena = QColor("#1c2548")
        okraj = QColor("#2a3663")
        vypln = QColor("#0e1430")

        if stav == progress.HOTOVA:
            prechod = QLinearGradient(obdelnik.topLeft(), obdelnik.bottomLeft())
            prechod.setColorAt(0, theme.barva(theme.AZUROVA, 90))
            prechod.setColorAt(1, theme.barva(theme.AZUROVA, 35))
            vypln = QBrush(prechod)
            okraj = QColor(theme.AZUROVA)
        elif stav in (progress.DOSTUPNA, progress.ROZPRACOVANA):
            puls = 0.5 + 0.5 * math.sin(cas * 3)
            okraj = theme.barva(theme.ORANZOVA, int(120 + 135 * puls))
            vypln = QColor("#161f40")

        malir.setPen(QPen(okraj, 2.4 if paluba.id == self._vybrana else 1.4,
                          Qt.PenStyle.DashLine if stav == progress.PRIPRAVUJEME else Qt.PenStyle.SolidLine))
        malir.setBrush(vypln)
        malir.drawRoundedRect(obdelnik, polomer, polomer)

        if stav == progress.ROZPRACOVANA and paluba.celkem:
            podil = paluba.vyreseno / paluba.celkem
            vnitrek = obdelnik.adjusted(3, 3, -3, -3)
            vyska = vnitrek.height() * podil
            hladina = QRectF(vnitrek.left(), vnitrek.bottom() - vyska, vnitrek.width(), vyska)
            prechod = QLinearGradient(hladina.topLeft(), hladina.bottomLeft())
            prechod.setColorAt(0, theme.barva(theme.AZUROVA, 80))
            prechod.setColorAt(1, theme.barva(theme.AZUROVA, 25))
            malir.setPen(Qt.PenStyle.NoPen)
            malir.setBrush(prechod)
            malir.drawRoundedRect(hladina, polomer * 0.7, polomer * 0.7)

        if pod_mysi and self._lze_otevrit(self._paluby.index(paluba)):
            malir.setPen(Qt.PenStyle.NoPen)
            malir.setBrush(QColor(255, 255, 255, 18))
            malir.drawRoundedRect(obdelnik, polomer, polomer)

        # číslo paluby
        velikost_cisla = max(14.0, min(obdelnik.width() * 0.2, 26.0))
        kolecko = QRectF(obdelnik.left() + 6, obdelnik.top() + 6, velikost_cisla, velikost_cisla)
        malir.setPen(Qt.PenStyle.NoPen)
        malir.setBrush(QColor(theme.AZUROVA) if stav == progress.HOTOVA else tlumena)
        malir.drawEllipse(kolecko)
        pismo = QFont(self.font())
        pismo.setPointSizeF(max(7.0, velikost_cisla * 0.38))
        pismo.setBold(True)
        malir.setFont(pismo)
        malir.setPen(QColor("#04121a") if stav == progress.HOTOVA else QColor(theme.TEXT))
        malir.drawText(kolecko, Qt.AlignmentFlag.AlignCenter, str(paluba.poradi))

        # světýlka úloh (zamčená paluba má místo nich zámek)
        if paluba.celkem and stav != progress.ZAMCENA:
            prumer = max(4.0, min(obdelnik.width() / (paluba.celkem * 2.4), 9.0))
            sirka = paluba.celkem * prumer * 1.8
            x = obdelnik.center().x() - sirka / 2 + prumer * 0.9
            y = obdelnik.top() + obdelnik.height() * 0.42
            for index in range(paluba.celkem):
                sviti = index < paluba.vyreseno
                if sviti:
                    zare = QRadialGradient(QPointF(x, y), prumer * 1.6)
                    zare.setColorAt(0, theme.barva(theme.AZUROVA, 160))
                    zare.setColorAt(1, theme.barva(theme.AZUROVA, 0))
                    malir.setPen(Qt.PenStyle.NoPen)
                    malir.setBrush(zare)
                    malir.drawEllipse(QPointF(x, y), prumer * 1.6, prumer * 1.6)
                malir.setPen(Qt.PenStyle.NoPen)
                malir.setBrush(QColor(theme.AZUROVA) if sviti else QColor("#2a3561"))
                malir.drawEllipse(QPointF(x, y), prumer / 2, prumer / 2)
                x += prumer * 1.8
        elif stav == progress.PRIPRAVUJEME:
            pismo.setPointSizeF(max(7.0, obdelnik.width() * 0.07))
            pismo.setBold(False)
            malir.setFont(pismo)
            malir.setPen(QColor("#56608a"))
            malir.drawText(
                QRectF(obdelnik.left(), obdelnik.top() + obdelnik.height() * 0.3, obdelnik.width(), obdelnik.height() * 0.2),
                Qt.AlignmentFlag.AlignCenter,
                "brzy",
            )

        if stav == progress.ZAMCENA:
            nakresli_zamek(
                malir,
                QPointF(obdelnik.center().x(), obdelnik.top() + obdelnik.height() * 0.45),
                min(obdelnik.width(), obdelnik.height()) * 0.18,
                QColor("#3a4574"),
            )

        # název
        pismo.setPointSizeF(max(7.0, min(obdelnik.width() * 0.075, 11.0)))
        pismo.setBold(stav != progress.PRIPRAVUJEME)
        malir.setFont(pismo)
        barva_nazvu = {
            progress.HOTOVA: QColor(theme.TEXT),
            progress.DOSTUPNA: QColor(theme.TEXT),
            progress.ROZPRACOVANA: QColor(theme.TEXT),
        }.get(stav, QColor("#5c6792"))
        malir.setPen(barva_nazvu)
        malir.drawText(
            obdelnik.adjusted(6, obdelnik.height() * 0.58, -6, -6),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            paluba.nazev,
        )

    def _kresli_robota(self, malir: QPainter, cas: float) -> None:
        if not self._aktualni:
            return
        for paluba, obdelnik in zip(self._paluby, self._obdelniky_palub()):
            if paluba.id == self._aktualni:
                velikost = max(22.0, min(obdelnik.width() * 0.36, 46.0))
                houpani = math.sin(cas * 2.2) * 3
                stred = QPointF(obdelnik.center().x(), obdelnik.top() - velikost * 0.95 + houpani)
                stin = QRadialGradient(QPointF(stred.x(), obdelnik.top() - 3), velikost * 0.5)
                stin.setColorAt(0, theme.barva(theme.AZUROVA, 70))
                stin.setColorAt(1, theme.barva(theme.AZUROVA, 0))
                malir.setPen(Qt.PenStyle.NoPen)
                malir.setBrush(stin)
                malir.drawEllipse(QPointF(stred.x(), obdelnik.top() - 3), velikost * 0.5, velikost * 0.12)
                nakresli_robota(malir, stred, velikost, cas)
                return
