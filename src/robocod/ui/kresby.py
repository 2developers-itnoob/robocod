"""Kreslené prvky hry: robot RC-7, hvězdičky, zámek, ikona aplikace."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

from robocod.ui import theme


def nakresli_robota(malir: QPainter, stred: QPointF, velikost: float, cas: float = 0.0) -> None:
    """Robot RC-7. ``velikost`` je šířka hlavy, ``cas`` řídí mrkání a světlo antény."""
    s = velikost
    malir.save()
    malir.translate(stred)
    malir.setRenderHint(QPainter.RenderHint.Antialiasing)

    kov = QLinearGradient(0, -s * 0.5, 0, s * 0.9)
    kov.setColorAt(0, QColor("#dfe6ff"))
    kov.setColorAt(1, QColor("#7d89b8"))
    obrys = QPen(QColor("#2a3563"), max(1.0, s * 0.04))

    # anténa
    malir.setPen(QPen(QColor("#9aa6d6"), max(1.0, s * 0.05)))
    malir.drawLine(QPointF(0, -s * 0.38), QPointF(0, -s * 0.62))
    svit = 0.5 + 0.5 * math.sin(cas * 4)
    malir.setPen(Qt.PenStyle.NoPen)
    malir.setBrush(theme.barva(theme.ORANZOVA, int(90 + 165 * svit)))
    malir.drawEllipse(QPointF(0, -s * 0.66), s * 0.09, s * 0.09)

    # tělo
    malir.setPen(obrys)
    malir.setBrush(QBrush(kov))
    malir.drawRoundedRect(QRectF(-s * 0.36, s * 0.34, s * 0.72, s * 0.5), s * 0.12, s * 0.12)
    malir.setPen(Qt.PenStyle.NoPen)
    malir.setBrush(QColor(theme.AZUROVA))
    malir.drawRoundedRect(QRectF(-s * 0.12, s * 0.48, s * 0.24, s * 0.1), s * 0.04, s * 0.04)

    # hlava
    malir.setPen(obrys)
    malir.setBrush(QBrush(kov))
    malir.drawRoundedRect(QRectF(-s * 0.5, -s * 0.38, s, s * 0.72), s * 0.2, s * 0.2)

    # hledí a oči
    malir.setPen(Qt.PenStyle.NoPen)
    malir.setBrush(QColor("#0b1330"))
    malir.drawRoundedRect(QRectF(-s * 0.38, -s * 0.2, s * 0.76, s * 0.36), s * 0.14, s * 0.14)
    mrk = (cas % 4.0) > 3.85
    malir.setBrush(QColor(theme.AZUROVA))
    for x in (-0.17, 0.17):
        if mrk:
            malir.drawRoundedRect(QRectF(s * x - s * 0.08, -s * 0.03, s * 0.16, s * 0.03), 2, 2)
        else:
            malir.drawEllipse(QPointF(s * x, -s * 0.02), s * 0.075, s * 0.085)
    malir.restore()


def cesta_hvezdy(stred: QPointF, vnejsi: float, vnitrni: float | None = None, cipu: int = 5) -> QPainterPath:
    vnitrni = vnitrni if vnitrni is not None else vnejsi * 0.45
    cesta = QPainterPath()
    for index in range(cipu * 2):
        uhel = -math.pi / 2 + index * math.pi / cipu
        polomer = vnejsi if index % 2 == 0 else vnitrni
        bod = QPointF(stred.x() + math.cos(uhel) * polomer, stred.y() + math.sin(uhel) * polomer)
        if index == 0:
            cesta.moveTo(bod)
        else:
            cesta.lineTo(bod)
    cesta.closeSubpath()
    return cesta


def nakresli_zamek(malir: QPainter, stred: QPointF, velikost: float, barva: QColor) -> None:
    s = velikost
    malir.save()
    malir.setRenderHint(QPainter.RenderHint.Antialiasing)
    malir.setPen(QPen(barva, max(1.5, s * 0.12)))
    malir.setBrush(Qt.BrushStyle.NoBrush)
    malir.drawArc(QRectF(stred.x() - s * 0.3, stred.y() - s * 0.62, s * 0.6, s * 0.6), 0, 180 * 16)
    malir.setPen(Qt.PenStyle.NoPen)
    malir.setBrush(barva)
    malir.drawRoundedRect(QRectF(stred.x() - s * 0.45, stred.y() - s * 0.3, s * 0.9, s * 0.7), s * 0.12, s * 0.12)
    malir.restore()


def ikona_aplikace() -> QIcon:
    ikona = QIcon()
    for velikost in (16, 32, 48, 64, 128, 256):
        obrazek = QPixmap(velikost, velikost)
        obrazek.fill(Qt.GlobalColor.transparent)
        malir = QPainter(obrazek)
        malir.setRenderHint(QPainter.RenderHint.Antialiasing)
        malir.setPen(Qt.PenStyle.NoPen)
        malir.setBrush(QColor(theme.PANEL))
        malir.drawRoundedRect(QRectF(0, 0, velikost, velikost), velikost * 0.22, velikost * 0.22)
        nakresli_robota(malir, QPointF(velikost / 2, velikost * 0.5), velikost * 0.58, 1.0)
        malir.end()
        ikona.addPixmap(obrazek)
    return ikona
