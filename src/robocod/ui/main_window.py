"""Hlavní okno: přepíná mezi mapou lodi a obrazovkou úlohy."""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QStackedWidget

from robocod import __version__
from robocod.engine.content import Obsah
from robocod.engine.progress import Postup
from robocod.ui.home_view import DomovskaObrazovka
from robocod.ui.kodex_dialog import KodexDialog
from robocod.ui.kresby import ikona_aplikace
from robocod.ui.task_view import ObrazovkaUlohy


class HlavniOkno(QMainWindow):
    def __init__(self, obsah: Obsah, postup: Postup):
        super().__init__()
        self.obsah = obsah
        self.postup = postup
        self.setWindowTitle(f"Robocod {__version__}")
        self.setWindowIcon(ikona_aplikace())
        self.setMinimumSize(1000, 660)

        self.zasobnik = QStackedWidget()
        self.setCentralWidget(self.zasobnik)

        self.domov = DomovskaObrazovka(obsah, postup)
        self.domov.otevrit_ulohu.connect(self.otevri_ulohu)
        self.domov.otevrit_kodex.connect(self.otevri_kodex)
        self.domov.otevrit_simulator.connect(self.otevri_simulator)
        self.zasobnik.addWidget(self.domov)

        self.obrazovka_ulohy = ObrazovkaUlohy(obsah, postup)
        self.obrazovka_ulohy.zpet.connect(self.ukaz_domov)
        self.obrazovka_ulohy.otevrit_ulohu.connect(self.otevri_ulohu)
        self.zasobnik.addWidget(self.obrazovka_ulohy)

    def otevri_ulohu(self, klic: str) -> None:
        uloha = self.obsah.uloha(klic)
        if uloha is None or not self.postup.je_odemcena(self.obsah, uloha):
            return
        self.obrazovka_ulohy.otevri(uloha)
        self.zasobnik.setCurrentWidget(self.obrazovka_ulohy)

    def otevri_simulator(self) -> None:
        self.obrazovka_ulohy.otevri(None)
        self.zasobnik.setCurrentWidget(self.obrazovka_ulohy)

    def otevri_kodex(self) -> None:
        KodexDialog(self.obsah, self.postup, self).exec()

    def ukaz_domov(self) -> None:
        self.domov.obnov()
        self.zasobnik.setCurrentWidget(self.domov)

    def closeEvent(self, udalost) -> None:
        self.obrazovka_ulohy.ukonci()
        super().closeEvent(udalost)
