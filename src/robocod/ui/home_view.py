"""Domovská obrazovka: mapa lodi, hodnost, XP a úlohy vybrané paluby."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from robocod.engine import progress
from robocod.engine.content import Kapitola, Obsah, Uloha
from robocod.engine.progress import Postup
from robocod.ui import theme
from robocod.ui.ship_map import InfoPaluby, MapaLodi
from robocod.ui.widgets import Hvezdy, Karta, KlikaciKarta


class _KartaUlohy(KlikaciKarta):
    def __init__(self, uloha: Uloha, poradi: int, stav: str, hvezdy: set[int]):
        super().__init__()
        self.uloha = uloha
        self.setFixedWidth(190)
        rozlozeni = QVBoxLayout(self)
        rozlozeni.setContentsMargins(14, 12, 14, 12)
        rozlozeni.setSpacing(6)

        horni = QHBoxLayout()
        cislo = QLabel(f"ÚKOL {poradi}")
        cislo.setObjectName("nadpisKarty")
        horni.addWidget(cislo)
        horni.addStretch()
        if stav != "zamceno":
            ukazatel = Hvezdy(14)
            ukazatel.nastav(hvezdy)
            horni.addWidget(ukazatel)
        rozlozeni.addLayout(horni)

        nazev = QLabel(uloha.nazev)
        nazev.setWordWrap(True)
        nazev.setStyleSheet("font-weight: 700; font-size: 11pt;")
        rozlozeni.addWidget(nazev)

        popisky = {
            "hotovo": (theme.ZELENA, "✓ Opraveno"),
            "dalsi": (theme.ORANZOVA, "▶ Další na řadě"),
            "zamceno": ("#56608a", "Zamčeno"),
        }
        barva, text = popisky[stav]
        stav_popisek = QLabel(text)
        stav_popisek.setStyleSheet(f"color: {barva}; font-size: 9.5pt;")
        rozlozeni.addWidget(stav_popisek)
        rozlozeni.addStretch()

        if stav == "zamceno":
            self.setCursor(Qt.CursorShape.ForbiddenCursor)
            self.setToolTip("Nejdřív vyřeš předchozí úkol.")
        elif stav == "dalsi":
            self.setStyleSheet(f"QFrame#karta {{ border-color: {theme.ORANZOVA}; }}")


class DomovskaObrazovka(QWidget):
    otevrit_ulohu = Signal(str)
    otevrit_kodex = Signal()
    otevrit_simulator = Signal()

    def __init__(self, obsah: Obsah, postup: Postup, parent: QWidget | None = None):
        super().__init__(parent)
        self.obsah = obsah
        self.postup = postup
        self._vybrana_kapitola: str | None = None

        rozlozeni = QVBoxLayout(self)
        rozlozeni.setContentsMargins(20, 16, 20, 20)
        rozlozeni.setSpacing(14)
        rozlozeni.addLayout(self._horni_lista())

        self.mapa = MapaLodi()
        self.mapa.paluba_zvolena.connect(self._vyber_kapitolu)
        self.mapa.nastav_animace(bool(postup.nastaveni("animace")))
        rozlozeni.addWidget(self.mapa, 3)

        self.panel_kapitoly = Karta()
        rozlozeni.addWidget(self.panel_kapitoly, 0)
        horni = QHBoxLayout()
        textova_cast = QVBoxLayout()
        self.nadpis_kapitoly = QLabel()
        self.nadpis_kapitoly.setObjectName("nadpisKarty")
        self.nazev_kapitoly = QLabel()
        self.nazev_kapitoly.setObjectName("titulek")
        self.popis_kapitoly = QLabel()
        self.popis_kapitoly.setObjectName("tlumeny")
        self.popis_kapitoly.setWordWrap(True)
        textova_cast.addWidget(self.nadpis_kapitoly)
        textova_cast.addWidget(self.nazev_kapitoly)
        textova_cast.addWidget(self.popis_kapitoly)
        horni.addLayout(textova_cast, 1)
        self.tlacitko_pokracovat = QPushButton("Pokračovat ▶")
        self.tlacitko_pokracovat.setObjectName("primarni")
        self.tlacitko_pokracovat.clicked.connect(self._pokracuj)
        horni.addWidget(self.tlacitko_pokracovat, 0, Qt.AlignmentFlag.AlignTop)
        self.panel_kapitoly.rozlozeni.addLayout(horni)

        self.posuvnik_uloh = QScrollArea()
        self.posuvnik_uloh.setWidgetResizable(True)
        self.posuvnik_uloh.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.posuvnik_uloh.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.posuvnik_uloh.setFixedHeight(128)
        self.posuvnik_uloh.setStyleSheet("background: transparent;")
        self.panel_kapitoly.rozlozeni.addWidget(self.posuvnik_uloh)

        self.obnov()

    def _horni_lista(self) -> QHBoxLayout:
        lista = QHBoxLayout()
        lista.setSpacing(14)

        logo = QLabel(
            f'<span style="font-size:22pt; font-weight:800; letter-spacing:4px; color:{theme.AZUROVA};">ROBO</span>'
            f'<span style="font-size:22pt; font-weight:800; letter-spacing:4px; color:{theme.ORANZOVA};">COD</span>'
            f'<br><span style="color:{theme.TLUMENY};">Oprav loď. Nauč se Python.</span>'
        )
        lista.addWidget(logo)
        lista.addStretch()

        hodnost_box = QVBoxLayout()
        hodnost_box.setSpacing(4)
        self.popisek_hodnosti = QLabel()
        self.popisek_hodnosti.setStyleSheet("font-weight: 700; font-size: 12pt;")
        self.ukazatel_xp = QProgressBar()
        self.ukazatel_xp.setFixedWidth(240)
        self.ukazatel_xp.setFixedHeight(10)
        self.popisek_xp = QLabel()
        self.popisek_xp.setObjectName("tlumeny")
        hodnost_box.addWidget(self.popisek_hodnosti)
        hodnost_box.addWidget(self.ukazatel_xp)
        hodnost_box.addWidget(self.popisek_xp)
        lista.addLayout(hodnost_box)

        self.popisek_hvezd = QLabel()
        self.popisek_hvezd.setStyleSheet("font-size: 13pt; font-weight: 700;")
        self.popisek_hvezd.setToolTip(
            "Za každý úkol můžeš získat 3 hvězdičky:\n"
            "★ vyřešení\n★ vyřešení bez nápovědy\n★ splněný bonus"
        )
        lista.addWidget(self.popisek_hvezd)

        kodex = QPushButton("Kodex")
        kodex.setToolTip("Sbírka pojmů, které už znáš")
        kodex.clicked.connect(self.otevrit_kodex)
        lista.addWidget(kodex)

        simulator = QPushButton("Simulátor")
        simulator.setToolTip("Volný režim – zkoušej si v Pythonu cokoli")
        simulator.clicked.connect(self.otevrit_simulator)
        lista.addWidget(simulator)

        nastaveni = QToolButton()
        nastaveni.setText("⋯")
        nastaveni.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(nastaveni)
        self.akce_animace = QAction("Animace pozadí", menu, checkable=True)
        self.akce_animace.setChecked(bool(self.postup.nastaveni("animace")))
        self.akce_animace.toggled.connect(self._prepni_animace)
        menu.addAction(self.akce_animace)
        nastaveni.setMenu(menu)
        lista.addWidget(nastaveni)
        return lista

    def _prepni_animace(self, zapnuto: bool) -> None:
        self.postup.nastav("animace", zapnuto)
        self.mapa.nastav_animace(zapnuto)

    # ------------------------------------------------------------ obnova

    def obnov(self) -> None:
        postup = self.postup
        aktualni = postup.aktualni_uloha(self.obsah)
        if self._vybrana_kapitola is None or not self.obsah.kapitola(self._vybrana_kapitola):
            self._vybrana_kapitola = aktualni.kapitola_id if aktualni else self.obsah.kapitoly[0].id

        self.popisek_hodnosti.setText(f"Hodnost: {postup.hodnost()}")
        dalsi = postup.dalsi_hodnost()
        if dalsi:
            nazev, hranice = dalsi
            dolni = postup.hranice_hodnosti()
            self.ukazatel_xp.setRange(0, hranice - dolni)
            self.ukazatel_xp.setValue(postup.xp - dolni)
            self.popisek_xp.setText(f"{postup.xp} XP · do hodnosti {nazev} zbývá {hranice - postup.xp} XP")
        else:
            self.ukazatel_xp.setRange(0, 1)
            self.ukazatel_xp.setValue(1)
            self.popisek_xp.setText(f"{postup.xp} XP · nejvyšší hodnost")
        celkem = 3 * len(self.obsah.vsechny_ulohy())
        self.popisek_hvezd.setText(f'<span style="color:{theme.HVEZDA}">★</span> {postup.celkem_hvezd()} / {celkem}')

        paluby = [
            InfoPaluby(
                id=k.id,
                poradi=k.poradi,
                nazev=k.nazev,
                stav=postup.stav_kapitoly(self.obsah, k),
                vyreseno=postup.vyreseno_v_kapitole(k),
                celkem=len(k.ulohy),
            )
            for k in self.obsah.kapitoly
        ]
        self.mapa.nastav_paluby(paluby, self._vybrana_kapitola, aktualni.kapitola_id if aktualni else None)
        self.tlacitko_pokracovat.setVisible(aktualni is not None)
        self._zobraz_kapitolu(self.obsah.kapitola(self._vybrana_kapitola))

    def _vyber_kapitolu(self, kapitola_id: str) -> None:
        self._vybrana_kapitola = kapitola_id
        self.obnov()

    def _zobraz_kapitolu(self, kapitola: Kapitola) -> None:
        stav = self.postup.stav_kapitoly(self.obsah, kapitola)
        vyreseno = self.postup.vyreseno_v_kapitole(kapitola)
        self.nadpis_kapitoly.setText(
            f"PALUBA {kapitola.poradi}" + (f" · OPRAVENO {vyreseno}/{len(kapitola.ulohy)}" if kapitola.ulohy else "")
        )
        self.nazev_kapitoly.setText(kapitola.nazev)
        popis = kapitola.popis
        if stav == progress.PRIPRAVUJEME:
            popis += "\n\nTuhle palubu teprve stavíme – přibude v další verzi hry."
        elif stav == progress.ZAMCENA:
            popis += "\n\nPaluba je zamčená. Nejdřív oprav paluby před ní."
        self.popis_kapitoly.setText(popis)

        obsah = QWidget()
        obsah.setObjectName("prusvitny")
        obsah.setStyleSheet("QWidget#prusvitny { background: transparent; }")
        rada = QHBoxLayout(obsah)
        rada.setContentsMargins(0, 4, 0, 4)
        rada.setSpacing(10)
        for poradi, uloha in enumerate(kapitola.ulohy, 1):
            if self.postup.je_vyresena(uloha.klic):
                stav_ulohy = "hotovo"
            elif self.postup.je_odemcena(self.obsah, uloha):
                stav_ulohy = "dalsi"
            else:
                stav_ulohy = "zamceno"
            karta = _KartaUlohy(uloha, poradi, stav_ulohy, self.postup.hvezdy(uloha.klic))
            if stav_ulohy != "zamceno":
                karta.klik.connect(lambda klic=uloha.klic: self.otevrit_ulohu.emit(klic))
            rada.addWidget(karta)
        rada.addStretch()
        self.posuvnik_uloh.setWidget(obsah)
        self.posuvnik_uloh.setVisible(bool(kapitola.ulohy))

    def _pokracuj(self) -> None:
        aktualni = self.postup.aktualni_uloha(self.obsah)
        if aktualni:
            self.otevrit_ulohu.emit(aktualni.klic)
