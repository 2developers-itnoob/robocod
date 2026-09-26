"""Kodex: sbírka pojmů, které hráč odemkl."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QTextBrowser, QVBoxLayout

from robocod.engine.content import Obsah
from robocod.engine.progress import Postup
from robocod.ui import theme
from robocod.ui.rich_text import blok_kodu_html, md_na_html


class KodexDialog(QDialog):
    def __init__(self, obsah: Obsah, postup: Postup, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Kodex – co už znáš")
        self.resize(900, 580)
        self.obsah = obsah
        odemcene = set(postup.odemcene_pojmy)

        rozlozeni = QVBoxLayout(self)
        rozlozeni.setContentsMargins(18, 16, 18, 18)
        nadpis = QLabel(f"KODEX · odemčeno {len(odemcene & set(obsah.kodex))} z {len(obsah.kodex)}")
        nadpis.setObjectName("nadpisKarty")
        rozlozeni.addWidget(nadpis)

        telo = QHBoxLayout()
        telo.setSpacing(14)
        self.seznam = QListWidget()
        self.seznam.setFixedWidth(280)
        self.detail = QTextBrowser()
        self.detail.setOpenLinks(False)
        telo.addWidget(self.seznam)
        telo.addWidget(self.detail, 1)
        rozlozeni.addLayout(telo, 1)

        for pojem_id in obsah.poradi_pojmu():
            pojem = obsah.kodex[pojem_id]
            if pojem_id in odemcene:
                polozka = QListWidgetItem(pojem.nazev)
                polozka.setData(Qt.ItemDataRole.UserRole, pojem_id)
            else:
                polozka = QListWidgetItem("???  – zatím zamčeno")
                polozka.setForeground(Qt.GlobalColor.darkGray)
                polozka.setFlags(Qt.ItemFlag.NoItemFlags)
            self.seznam.addItem(polozka)

        self.seznam.currentItemChanged.connect(self._zobraz)
        prvni = next((i for i in range(self.seznam.count()) if self.seznam.item(i).data(Qt.ItemDataRole.UserRole)), None)
        if prvni is not None:
            self.seznam.setCurrentRow(prvni)
        else:
            self.detail.setHtml(md_na_html("Kodex je zatím prázdný. Pojmy se odemykají vyřešením úkolů."))

    def _zobraz(self, polozka: QListWidgetItem | None) -> None:
        if polozka is None or not polozka.data(Qt.ItemDataRole.UserRole):
            return
        pojem = self.obsah.kodex[polozka.data(Qt.ItemDataRole.UserRole)]
        obsah = (
            f'<h2 style="color:{theme.AZUROVA}">{pojem.nazev}</h2>'
            + md_na_html(pojem.vysvetleni)
            + (f'<p style="color:{theme.TLUMENY}">Příklad:</p>' + blok_kodu_html(pojem.priklad) if pojem.priklad else "")
        )
        self.detail.setHtml(obsah)
