"""Obrazovka úlohy: příběh a zadání vlevo, editor a výsledky vpravo.

Stejná obrazovka slouží i jako Simulátor (volný režim bez úlohy).
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from robocod.engine import names
from robocod.engine.checks import (
    VysledekKontroly,
    popis_testu,
    zkontroluj_bonus,
    zkontroluj_pozadavky,
    zkontroluj_ulohu,
)
from robocod.engine.content import Obsah, Uloha
from robocod.engine.errors import cesky_typ, preloz_chybu
from robocod.engine.progress import HVEZDA_BEZ_NAPOVEDY, HVEZDA_BONUS, Odmena, Postup
from robocod.engine.runner import VysledekBehu, spust_kod
from robocod.ui import theme
from robocod.ui.editor import EditorKodu
from robocod.ui.rich_text import md_na_html, radek_na_html
from robocod.ui.success_overlay import OknoUspechu
from robocod.ui.widgets import Hvezdy, Karta, Legenda, bohaty_popisek, vycisti_rozlozeni

UVODNI_KOD_SIMULATORU = '''# Simulátor – volný režim. Tady se nic nehodnotí, zkoušej, co tě napadne.
# Odpovědi pro input() piš do políčka pod editorem (víc odpovědí odděl středníkem).

jmeno_lode = "Orion"
zbyvajici_palivo = 450

print(f"Loď {jmeno_lode} má {zbyvajici_palivo} litrů paliva.")
'''


@dataclass
class VysledekSpusteni:
    beh: VysledekBehu
    kontrola: VysledekKontroly | None = None
    bonus: VysledekKontroly | None = None


def spocitej(uloha: Uloha | None, kod: str, vstupy: list[str], uz_vyresena: bool) -> VysledekSpusteni:
    """Spustí kód s odpověďmi z políčka a (u úlohy) zkontroluje řešení i bonus."""
    beh = spust_kod(kod, vstupy)
    if uloha is None:
        return VysledekSpusteni(beh)
    kontrola = zkontroluj_ulohu(uloha, kod)
    bonus = None
    if uloha.bonus and (uz_vyresena or kontrola.ok):
        bonus = zkontroluj_bonus(uloha, kod)
    return VysledekSpusteni(beh, kontrola, bonus)


def rozdel_vstupy(text: str) -> list[str]:
    if not text.strip():
        return []
    return [cast.strip() for cast in text.split(";")]


class _Vlakno(QThread):
    hotovo = Signal(object)

    def __init__(self, funkce, parent=None):
        super().__init__(parent)
        self._funkce = funkce

    def run(self) -> None:
        try:
            vysledek = self._funkce()
        except Exception as chyba:  # noqa: BLE001 – chyba hry se musí ukázat, ne shodit okno
            vysledek = chyba
        self.hotovo.emit(vysledek)


class _SeznamKontrol(QWidget):
    """Seznam kontrol s ikonkami ✓ / ✗ / •."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("prusvitny")
        self.rozlozeni = QVBoxLayout(self)
        self.rozlozeni.setContentsMargins(0, 0, 0, 0)
        self.rozlozeni.setSpacing(4)

    def nastav(self, polozky: list[tuple[bool | None, str]]) -> None:
        vycisti_rozlozeni(self.rozlozeni)
        for ok, text in polozky:
            if ok is None:
                ikona, barva = "•", theme.TLUMENY
            elif ok:
                ikona, barva = "✓", theme.ZELENA
            else:
                ikona, barva = "✗", theme.CERVENA
            popisek = bohaty_popisek(
                f'<span style="color:{barva}; font-weight:700;">{ikona}</span>&nbsp; {radek_na_html(text)}'
            )
            self.rozlozeni.addWidget(popisek)


class _ZpetnaVazba(QTextBrowser):
    """Hláška po spuštění. Výšku si určí podle textu, dlouhý text se posouvá."""

    radek_kliknut = Signal(int)

    MAX_VYSKA = 260
    BARVY = {
        "ok": (theme.ZELENA, "#0f2a1f"),
        "chyba": (theme.CERVENA, "#2e1220"),
        "rada": (theme.ORANZOVA, "#2b1f10"),
        "info": (theme.AZUROVA, "#0f2233"),
    }

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.anchorClicked.connect(self._odkaz)
        self.hide()

    def ukaz(self, druh: str, nadpis: str, text_md: str = "", puvodni: str = "", radek: int | None = None) -> None:
        barva, pozadi = self.BARVY[druh]
        self.setStyleSheet(
            f"QTextBrowser {{ background: {pozadi}; border: 1px solid {barva}; border-radius: 10px; padding: 6px 8px; }}"
        )
        obsah = (
            f'<p style="font-size:12pt; font-weight:700; color:{barva}; margin:0 0 6px 0;">{html.escape(nadpis)}</p>'
        )
        if text_md:
            obsah += md_na_html(text_md)
        if radek:
            obsah += f'<p><a style="color:{theme.AZUROVA}" href="radek:{radek}">Přejít na řádek {radek} ▸</a></p>'
        if puvodni:
            obsah += (
                f'<p style="color:{theme.TLUMENY}; font-size:9pt; margin:0;">'
                f"Python píše: {html.escape(puvodni)}</p>"
            )
        self.setHtml(obsah)
        self.show()
        self._prizpusob_vysku()

    def skryj(self) -> None:
        self.hide()

    def _prizpusob_vysku(self) -> None:
        dokument = self.document()
        dokument.setTextWidth(self.viewport().width())
        okraje = self.height() - self.viewport().height()
        self.setFixedHeight(min(int(dokument.size().height()) + okraje + 2, self.MAX_VYSKA))

    def resizeEvent(self, udalost) -> None:
        super().resizeEvent(udalost)
        if self.isVisible() and udalost.size().width() != udalost.oldSize().width():
            self._prizpusob_vysku()

    def _odkaz(self, odkaz) -> None:
        text = odkaz.toString()
        if text.startswith("radek:"):
            self.radek_kliknut.emit(int(text.split(":", 1)[1]))


class ObrazovkaUlohy(QWidget):
    zpet = Signal()
    otevrit_ulohu = Signal(str)

    def __init__(self, obsah: Obsah, postup: Postup, parent: QWidget | None = None):
        super().__init__(parent)
        self.obsah = obsah
        self.postup = postup
        self.uloha: Uloha | None = None
        self._vlakno: _Vlakno | None = None

        rozlozeni = QVBoxLayout(self)
        rozlozeni.setContentsMargins(16, 12, 16, 16)
        rozlozeni.setSpacing(10)
        rozlozeni.addLayout(self._horni_lista())

        hlavni = QSplitter(Qt.Orientation.Horizontal)
        hlavni.setHandleWidth(10)
        hlavni.addWidget(self._levy_panel())
        hlavni.addWidget(self._pravy_panel())
        hlavni.setStretchFactor(0, 0)
        hlavni.setStretchFactor(1, 1)
        hlavni.setSizes([400, 900])
        rozlozeni.addWidget(hlavni, 1)

        self.uspech = OknoUspechu(self)
        self.uspech.dalsi.connect(self._dalsi_uloha)
        self.uspech.zpet_na_mapu.connect(self.zpet)

        self._casovac_ulozeni = QTimer(self)
        self._casovac_ulozeni.setSingleShot(True)
        self._casovac_ulozeni.setInterval(800)
        self._casovac_ulozeni.timeout.connect(self.uloz_kod)
        self.editor.textChanged.connect(self._casovac_ulozeni.start)

        QShortcut(QKeySequence("F5"), self, activated=self.spust)

    # ------------------------------------------------------------ stavba

    def _horni_lista(self) -> QHBoxLayout:
        lista = QHBoxLayout()
        zpet = QPushButton("← Mapa lodi")
        zpet.setObjectName("odkaz")
        zpet.clicked.connect(self._zpet)
        lista.addWidget(zpet)
        self.drobecky = QLabel()
        self.drobecky.setObjectName("tlumeny")
        lista.addWidget(self.drobecky)
        lista.addStretch()
        self.hvezdy = Hvezdy(20)
        self.hvezdy.setToolTip("★ vyřešení  ★ bez nápovědy  ★ bonus")
        lista.addWidget(self.hvezdy)
        return lista

    def _levy_panel(self) -> QWidget:
        posuvnik = QScrollArea()
        posuvnik.setWidgetResizable(True)
        posuvnik.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        posuvnik.setMinimumWidth(320)
        obsah = QWidget()
        sloupec = QVBoxLayout(obsah)
        sloupec.setContentsMargins(0, 0, 8, 0)
        sloupec.setSpacing(12)

        self.karta_pribehu = Karta("Palubní počítač ORA")
        self.karta_pribehu.setStyleSheet(
            f"QFrame#karta {{ border-left: 3px solid {theme.AZUROVA}; }}"
        )
        self.text_pribehu = bohaty_popisek()
        self.karta_pribehu.rozlozeni.addWidget(self.text_pribehu)
        sloupec.addWidget(self.karta_pribehu)

        self.karta_zadani = Karta("Úkol")
        self.nazev_ulohy = QLabel()
        self.nazev_ulohy.setObjectName("titulek")
        self.nazev_ulohy.setWordWrap(True)
        self.text_zadani = bohaty_popisek()
        self.karta_zadani.rozlozeni.addWidget(self.nazev_ulohy)
        self.karta_zadani.rozlozeni.addWidget(self.text_zadani)
        sloupec.addWidget(self.karta_zadani)

        self.karta_kontrol = Karta("Kontroly palubního počítače")
        self.kontroly = _SeznamKontrol()
        self.karta_kontrol.rozlozeni.addWidget(self.kontroly)
        sloupec.addWidget(self.karta_kontrol)

        self.karta_napoved = Karta("Nápověda")
        self.napovedy_box = QVBoxLayout()
        self.napovedy_box.setSpacing(8)
        self.karta_napoved.rozlozeni.addLayout(self.napovedy_box)
        sloupec.addWidget(self.karta_napoved)

        self.karta_bonusu = Karta("Bonus ★")
        self.karta_bonusu.setStyleSheet(f"QFrame#karta {{ border-left: 3px solid {theme.HVEZDA}; }}")
        self.text_bonusu = bohaty_popisek()
        self.stav_bonusu = QLabel()
        self.stav_bonusu.setWordWrap(True)
        self.kontroly_bonusu = _SeznamKontrol()
        self.karta_bonusu.rozlozeni.addWidget(self.text_bonusu)
        self.karta_bonusu.rozlozeni.addWidget(self.stav_bonusu)
        self.karta_bonusu.rozlozeni.addWidget(self.kontroly_bonusu)
        sloupec.addWidget(self.karta_bonusu)

        sloupec.addStretch()
        posuvnik.setWidget(obsah)
        return posuvnik

    def _pravy_panel(self) -> QWidget:
        svisly = QSplitter(Qt.Orientation.Vertical)
        svisly.setHandleWidth(10)

        horni = QWidget()
        horni_rozlozeni = QVBoxLayout(horni)
        horni_rozlozeni.setContentsMargins(0, 0, 0, 0)
        horni_rozlozeni.setSpacing(8)

        nad_editorem = QHBoxLayout()
        nad_editorem.addWidget(Legenda(), 1)
        self.tlacitko_obnovit = QPushButton("↺ Začít znovu")
        self.tlacitko_obnovit.setToolTip("Vrátí kód do původní podoby z úkolu")
        self.tlacitko_obnovit.clicked.connect(self._obnov_kod)
        nad_editorem.addWidget(self.tlacitko_obnovit)
        horni_rozlozeni.addLayout(nad_editorem)

        self.editor = EditorKodu()
        self.editor.setMinimumHeight(200)
        self.editor.spustit.connect(self.spust)
        horni_rozlozeni.addWidget(self.editor, 1)

        spousteni = QHBoxLayout()
        self.popisek_vstupu = QLabel("Odpovědi pro input():")
        self.popisek_vstupu.setObjectName("tlumeny")
        self.pole_vstupu = QLineEdit()
        self.pole_vstupu.setFont(theme.pismo_kodu(11))
        self.pole_vstupu.setPlaceholderText("např. Jana; 12   (víc odpovědí odděl středníkem)")
        self.pole_vstupu.setToolTip(
            "Co má program dostat, když se zeptá pomocí input().\n"
            "Každá odpověď jde popořadě na jedno volání input(), oddělují se středníkem."
        )
        self.pole_vstupu.returnPressed.connect(self.spust)
        spousteni.addWidget(self.popisek_vstupu)
        spousteni.addWidget(self.pole_vstupu, 1)
        spousteni.addStretch(0)
        self.tlacitko_spustit = QPushButton("▶  Spustit")
        self.tlacitko_spustit.setObjectName("primarni")
        self.tlacitko_spustit.setToolTip("Spustí program a zkontroluje ho (Ctrl+Enter nebo F5)")
        self.tlacitko_spustit.clicked.connect(self.spust)
        spousteni.addWidget(self.tlacitko_spustit)
        horni_rozlozeni.addLayout(spousteni)
        svisly.addWidget(horni)

        dolni = QWidget()
        dolni_rozlozeni = QVBoxLayout(dolni)
        dolni_rozlozeni.setContentsMargins(0, 0, 0, 0)
        dolni_rozlozeni.setSpacing(8)
        self.zpetna_vazba = _ZpetnaVazba()
        self.zpetna_vazba.radek_kliknut.connect(self.editor.jdi_na_radek)
        dolni_rozlozeni.addWidget(self.zpetna_vazba)

        vystupy = QSplitter(Qt.Orientation.Horizontal)
        vystupy.setHandleWidth(10)
        vystup_box = QWidget()
        vystup_rozlozeni = QVBoxLayout(vystup_box)
        vystup_rozlozeni.setContentsMargins(0, 0, 0, 0)
        vystup_rozlozeni.setSpacing(4)
        nadpis_vystupu = QLabel("VÝSTUP PROGRAMU")
        nadpis_vystupu.setObjectName("nadpisKarty")
        self.vystup = QPlainTextEdit()
        self.vystup.setReadOnly(True)
        self.vystup.setFont(theme.pismo_kodu(11.5))
        self.vystup.setPlaceholderText("Tady se objeví, co program vypíše.")
        self.vystup.setMinimumHeight(90)
        vystup_rozlozeni.addWidget(nadpis_vystupu)
        vystup_rozlozeni.addWidget(self.vystup)
        vystupy.addWidget(vystup_box)

        pamet_box = QWidget()
        pamet_rozlozeni = QVBoxLayout(pamet_box)
        pamet_rozlozeni.setContentsMargins(0, 0, 0, 0)
        pamet_rozlozeni.setSpacing(4)
        nadpis_pameti = QLabel("PAMĚŤ PROGRAMU")
        nadpis_pameti.setObjectName("nadpisKarty")
        nadpis_pameti.setToolTip("Co zůstalo v proměnných (krabičkách), když program skončil.")
        self.pamet = QTableWidget(0, 3)
        self.pamet.setHorizontalHeaderLabels(["Jméno", "Typ", "Hodnota"])
        self.pamet.verticalHeader().hide()
        self.pamet.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.pamet.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.pamet.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pamet.setShowGrid(False)
        hlavicka = self.pamet.horizontalHeader()
        hlavicka.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hlavicka.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hlavicka.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.pamet.setFont(theme.pismo_kodu(10.5))
        pamet_rozlozeni.addWidget(nadpis_pameti)
        pamet_rozlozeni.addWidget(self.pamet)
        vystupy.addWidget(pamet_box)
        vystupy.setSizes([600, 380])
        dolni_rozlozeni.addWidget(vystupy, 1)
        svisly.addWidget(dolni)

        svisly.setStretchFactor(0, 3)
        svisly.setStretchFactor(1, 2)
        svisly.setSizes([520, 330])
        return svisly

    # ------------------------------------------------------------ otevření

    def otevri(self, uloha: Uloha | None) -> None:
        """Otevře úlohu, nebo Simulátor, když je ``uloha`` None."""
        self.uloz_kod()
        self.uloha = uloha
        self.uspech.hide()
        self.zpetna_vazba.skryj()
        self.vystup.clear()
        self.pamet.setRowCount(0)

        simulator = uloha is None
        for karta in (self.karta_kontrol, self.karta_napoved, self.karta_bonusu):
            karta.setVisible(not simulator)
        self.hvezdy.setVisible(not simulator)

        if simulator:
            self.drobecky.setText("Simulátor · volný režim")
            self.karta_pribehu.nadpis.setText("SIMULÁTOR")
            self.text_pribehu.setText(md_na_html(
                "Tady můžeš zkoušet cokoli. Nic se nehodnotí a kód se ti sám ukládá.\n\n"
                "Najeď myší na jakékoli slovo v editoru a Robocod ti řekne, co znamená "
                "a jestli je to slovo Pythonu, nebo tvoje jméno."
            ))
            self.karta_zadani.hide()
            self.editor.nastav_kod(self.postup.simulator_kod or UVODNI_KOD_SIMULATORU)
            self.pole_vstupu.setText("")
            self._nastav_vstupy_viditelne(True)
            self.tlacitko_obnovit.setVisible(False)
            self.editor.setFocus()
            return

        self.karta_zadani.show()
        self.tlacitko_obnovit.setVisible(True)
        kapitola = self.obsah.kapitola(uloha.kapitola_id)
        poradi = kapitola.ulohy.index(uloha) + 1
        self.drobecky.setText(f"Paluba {kapitola.poradi} · {kapitola.nazev} · Úkol {poradi}/{len(kapitola.ulohy)}")
        jmena_ulohy = names.definovana_jmena((uloha.reseni_kod or "") + "\n" + uloha.start_kod)

        self.karta_pribehu.nadpis.setText("PALUBNÍ POČÍTAČ ORA")
        self.karta_pribehu.setVisible(bool(uloha.pribeh))
        self.text_pribehu.setText(md_na_html(uloha.pribeh, jmena_ulohy))
        self.nazev_ulohy.setText(uloha.nazev)
        self.text_zadani.setText(md_na_html(uloha.zadani, jmena_ulohy))

        if uloha.bonus:
            self.text_bonusu.setText(md_na_html(uloha.bonus.popis, jmena_ulohy))
        self.karta_bonusu.setVisible(uloha.bonus is not None)
        self.kontroly_bonusu.nastav([])

        self.editor.nastav_kod(self.postup.kod(uloha.klic) or uloha.start_kod)
        self._nastav_vstupy_viditelne(uloha.pouziva_vstupy)
        testy_se_vstupy = [t for t in uloha.testy if t.vstupy] or [
            t for t in (uloha.bonus.testy if uloha.bonus else []) if t.vstupy
        ]
        self.pole_vstupu.setText("; ".join(testy_se_vstupy[0].vstupy) if testy_se_vstupy else "")

        self._ukaz_cekajici_kontroly()
        self._obnov_napovedy()
        self._obnov_hvezdy()
        self._obnov_stav_bonusu()
        self.editor.setFocus()

    def _nastav_vstupy_viditelne(self, viditelne: bool) -> None:
        self.popisek_vstupu.setVisible(viditelne)
        self.pole_vstupu.setVisible(viditelne)

    def _ukaz_cekajici_kontroly(self) -> None:
        uloha = self.uloha
        polozky: list[tuple[bool | None, str]] = [
            (None, popis_testu(test, poradi, len(uloha.testy))) for poradi, test in enumerate(uloha.testy, 1)
        ]
        polozky += [(None, p.popis) for p in zkontroluj_pozadavky("", uloha.pozadavky)]
        self.kontroly.nastav(polozky)

    def _obnov_hvezdy(self, animovat: list[int] | None = None) -> None:
        if self.uloha:
            self.hvezdy.nastav(self.postup.hvezdy(self.uloha.klic), animovat)

    def _obnov_stav_bonusu(self) -> None:
        if not self.uloha or not self.uloha.bonus:
            return
        if HVEZDA_BONUS in self.postup.hvezdy(self.uloha.klic):
            text, barva = "★ Bonus splněn", theme.HVEZDA
        elif self.postup.je_vyresena(self.uloha.klic):
            text, barva = "Zatím nesplněno – uprav kód a spusť ho znovu.", theme.TLUMENY
        else:
            text, barva = "Bonus se kontroluje, až vyřešíš hlavní úkol.", theme.TLUMENY
        self.stav_bonusu.setText(f'<span style="color:{barva}">{text}</span>')

    # ------------------------------------------------------------ nápovědy

    def _obnov_napovedy(self) -> None:
        vycisti_rozlozeni(self.napovedy_box)
        uloha = self.uloha
        if not uloha.napovedy:
            self.karta_napoved.hide()
            return
        self.karta_napoved.show()
        odhaleno = self.postup.pouzite_napovedy(uloha.klic)
        jmena = names.definovana_jmena((uloha.reseni_kod or "") + "\n" + uloha.start_kod)
        for index, napoveda in enumerate(uloha.napovedy):
            if index < odhaleno:
                popisek = bohaty_popisek(
                    f'<span style="color:{theme.ORANZOVA}; font-weight:700;">{index + 1}.</span> '
                    + md_na_html(napoveda, jmena)
                )
                self.napovedy_box.addWidget(popisek)
            elif index == odhaleno:
                tlacitko = QPushButton(f"Ukázat nápovědu {index + 1} z {len(uloha.napovedy)}")
                tlacitko.clicked.connect(self._odhal_napovedu)
                self.napovedy_box.addWidget(tlacitko)
        if odhaleno == 0 and not self.postup.je_vyresena(uloha.klic):
            info = QLabel("Když to zvládneš bez nápovědy, získáš hvězdičku navíc.")
            info.setObjectName("tlumeny")
            info.setWordWrap(True)
            self.napovedy_box.addWidget(info)

    def _odhal_napovedu(self) -> None:
        uloha = self.uloha
        odhaleno = self.postup.pouzite_napovedy(uloha.klic)
        if odhaleno == 0 and HVEZDA_BEZ_NAPOVEDY not in self.postup.hvezdy(uloha.klic):
            odpoved = QMessageBox.question(
                self,
                "Ukázat nápovědu?",
                "Když si nápovědu ukážeš, nezískáš za tenhle úkol hvězdičku „bez nápovědy“.\n\nUkázat?",
            )
            if odpoved != QMessageBox.StandardButton.Yes:
                return
        self.postup.zaznamenej_napovedu(uloha.klic, odhaleno + 1)
        self._obnov_napovedy()

    # ------------------------------------------------------------ spuštění

    def spust(self) -> None:
        if self._vlakno is not None:
            return
        self.uloz_kod()
        kod = self.editor.kod()
        vstupy = rozdel_vstupy(self.pole_vstupu.text()) if not self.pole_vstupu.isHidden() else []
        uloha = self.uloha
        uz_vyresena = bool(uloha and self.postup.je_vyresena(uloha.klic))
        self.tlacitko_spustit.setEnabled(False)
        self.tlacitko_spustit.setText("Běží…")
        self._vlakno = _Vlakno(lambda: spocitej(uloha, kod, vstupy, uz_vyresena), self)
        self._vlakno.hotovo.connect(self._po_spusteni)
        self._vlakno.start()

    def _po_spusteni(self, vysledek) -> None:
        self._vlakno.wait()
        self._vlakno.deleteLater()
        self._vlakno = None
        self.tlacitko_spustit.setEnabled(True)
        self.tlacitko_spustit.setText("▶  Spustit")
        if isinstance(vysledek, Exception):
            self.zpetna_vazba.ukaz("chyba", "Robocod narazil na vnitřní chybu", f"`{vysledek!r}`")
            return
        self.zobraz_vysledek(vysledek)

    def zobraz_vysledek(self, vysledek: VysledekSpusteni) -> None:
        beh = vysledek.beh
        kod = self.editor.kod()
        self._zobraz_vystup(beh)
        self._zobraz_pamet(beh)
        self.editor.hodnoty = beh.promenne

        chyba = preloz_chybu(beh.chyba, kod, beh.vstupy) if beh.chyba else None
        self.editor.oznac_chybu(chyba.radek if chyba else None)

        uloha = self.uloha
        if uloha is None:
            if chyba:
                self.zpetna_vazba.ukaz("chyba", chyba.nadpis, chyba.vysvetleni, chyba.puvodni, chyba.radek)
            else:
                self.zpetna_vazba.ukaz("info", "Program doběhl bez chyby.")
            return

        kontrola, bonus = vysledek.kontrola, vysledek.bonus
        self.kontroly.nastav(
            [(t.ok, t.popis) for t in kontrola.testy] + [(p.ok, p.popis) for p in kontrola.pozadavky]
        )
        if bonus:
            self.kontroly_bonusu.nastav(
                [(t.ok, t.popis) for t in bonus.testy] + [(p.ok, p.popis) for p in bonus.pozadavky]
            )

        odmeny: list[Odmena] = []
        if kontrola.ok and (odmena := self.postup.zaznamenej_vyreseni(uloha)):
            odmeny.append(odmena)
        bonus_ok = bool(bonus and bonus.ok)
        if bonus_ok and (odmena := self.postup.zaznamenej_bonus(uloha)):
            odmeny.append(odmena)

        if chyba and not (kontrola.ok or bonus_ok):
            self.zpetna_vazba.ukaz("chyba", chyba.nadpis, chyba.vysvetleni, chyba.puvodni, chyba.radek)
        elif kontrola.ok and bonus_ok:
            self.zpetna_vazba.ukaz("ok", "Systém opraven a bonus splněn! ★")
        elif kontrola.ok:
            text = "Palubní počítač hlásí: všechny kontroly prošly."
            if uloha.bonus and bonus and not bonus.ok:
                text += "\n\nChceš třetí hvězdičku? Zkus **bonus** vlevo dole."
            self.zpetna_vazba.ukaz("ok", "Systém opraven!", text)
        elif bonus_ok:
            self.zpetna_vazba.ukaz("ok", "Bonus splněn! ★", "Program teď dělá víc, než chtěl původní úkol – to je v pořádku.")
        else:
            problem = kontrola.prvni_problem() or ""
            if self.postup.je_vyresena(uloha.klic) and bonus and not bonus.ok:
                problem = bonus.prvni_problem() or problem
                self.zpetna_vazba.ukaz("rada", "Bonus ještě není hotový", problem)
            else:
                prvni_chyba = next((t.chyba for t in kontrola.testy if t.chyba), None)
                self.zpetna_vazba.ukaz(
                    "rada",
                    "Ještě to není ono",
                    problem,
                    prvni_chyba.puvodni if prvni_chyba else "",
                    prvni_chyba.radek if prvni_chyba else None,
                )

        nove_hvezdy = [h for o in odmeny for h in o.nove_hvezdy]
        self._obnov_hvezdy(nove_hvezdy)
        self._obnov_stav_bonusu()
        if odmeny:
            self._obnov_napovedy()
            self._ukaz_uspech(odmeny)

    def _zobraz_vystup(self, beh: VysledekBehu) -> None:
        self.vystup.clear()
        if beh.vystup:
            self.vystup.setPlainText(beh.vystup.rstrip("\n"))
        if beh.chyba:
            radek = f" na řádku {beh.chyba.radek}" if beh.chyba.radek else ""
            self.vystup.appendHtml(f'<span style="color:{theme.CERVENA}">✗ Program skončil chybou{radek}.</span>')
        elif not beh.vystup:
            self.vystup.appendHtml(f'<span style="color:{theme.TLUMENY}">(program nic nevypsal)</span>')

    def _zobraz_pamet(self, beh: VysledekBehu) -> None:
        promenne = [(j, p) for j, p in beh.promenne.items() if p.typ not in ("function", "type")]
        self.pamet.setRowCount(len(promenne))
        for radek, (jmeno, promenna) in enumerate(promenne):
            polozka_jmena = QTableWidgetItem(jmeno)
            polozka_jmena.setForeground(QColor(theme.AZUROVA))
            polozka_typu = QTableWidgetItem(cesky_typ(promenna.typ))
            polozka_typu.setForeground(QColor(theme.TLUMENY))
            polozka_typu.setToolTip(f"V Pythonu: {promenna.typ}")
            polozka_hodnoty = QTableWidgetItem(promenna.popis)
            self.pamet.setItem(radek, 0, polozka_jmena)
            self.pamet.setItem(radek, 1, polozka_typu)
            self.pamet.setItem(radek, 2, polozka_hodnoty)

    def _ukaz_uspech(self, odmeny: list[Odmena]) -> None:
        uloha = self.uloha
        kapitola = self.obsah.kapitola(uloha.kapitola_id)
        kapitola_hotova = self.postup.vyreseno_v_kapitole(kapitola) == len(kapitola.ulohy)
        dalsi = self.obsah.dalsi_uloha(uloha)
        pojmy = [self.obsah.kodex[p].nazev for o in odmeny for p in o.nove_pojmy if p in self.obsah.kodex]
        self.uspech.ukaz(
            jen_bonus=all(o.nove_hvezdy == [HVEZDA_BONUS] for o in odmeny),
            hvezdy=self.postup.hvezdy(uloha.klic),
            nove_hvezdy=[h for o in odmeny for h in o.nove_hvezdy],
            xp=sum(o.xp for o in odmeny),
            nova_hodnost=next((o.nova_hodnost for o in odmeny if o.nova_hodnost), None),
            nove_pojmy=pojmy,
            hotova_paluba=kapitola.nazev if kapitola_hotova and not all(
                o.nove_hvezdy == [HVEZDA_BONUS] for o in odmeny
            ) else None,
            ma_dalsi=dalsi is not None,
            bonus_ceka=bool(uloha.bonus) and HVEZDA_BONUS not in self.postup.hvezdy(uloha.klic),
        )

    def _dalsi_uloha(self) -> None:
        dalsi = self.obsah.dalsi_uloha(self.uloha) if self.uloha else None
        if dalsi:
            self.otevrit_ulohu.emit(dalsi.klic)
        else:
            self.zpet.emit()

    # ------------------------------------------------------------ ostatní

    def uloz_kod(self) -> None:
        self._casovac_ulozeni.stop()
        if not hasattr(self, "editor"):
            return
        kod = self.editor.kod()
        if self.uloha is not None:
            if kod != (self.postup.kod(self.uloha.klic) or self.uloha.start_kod):
                self.postup.uloz_kod(self.uloha.klic, kod)
        elif kod and kod != self.postup.simulator_kod:
            self.postup.simulator_kod = kod

    def ukonci(self) -> None:
        """Před zavřením okna: uloží kód a počká na běžící program (nejvýš na časový limit)."""
        self.uloz_kod()
        if self._vlakno is not None:
            self._vlakno.wait()

    def _obnov_kod(self) -> None:
        if not self.uloha:
            return
        odpoved = QMessageBox.question(
            self, "Začít znovu?", "Kód se vrátí do původní podoby z úkolu. Tvoje úpravy se ztratí.\n\nPokračovat?"
        )
        if odpoved == QMessageBox.StandardButton.Yes:
            self.editor.nastav_kod(self.uloha.start_kod)
            self.postup.uloz_kod(self.uloha.klic, self.uloha.start_kod)
            self.zpetna_vazba.skryj()

    def _zpet(self) -> None:
        self.uloz_kod()
        self.zpet.emit()

    def resizeEvent(self, udalost) -> None:
        super().resizeEvent(udalost)
        self.uspech.setGeometry(self.rect())
