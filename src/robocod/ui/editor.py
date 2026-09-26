"""Editor kódu: barvy slov, čísla řádků, vysvětlení pod myší, chytré odsazování."""

from __future__ import annotations

import html

from PySide6.QtCore import QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QKeyEvent,
    QPainter,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget

from robocod.engine import names
from robocod.engine.errors import cesky_typ
from robocod.engine.runner import Promenna
from robocod.ui import slovnik, theme

ODSAZENI = "    "


class ZvyraznovacPythonu(QSyntaxHighlighter):
    def __init__(self, dokument):
        super().__init__(dokument)
        self.jmena = names.Jmena()
        self._formaty: dict[str, QTextCharFormat] = {}
        for druh, barva in theme.BARVY_KODU.items():
            format_ = QTextCharFormat()
            format_.setForeground(QColor(barva))
            if druh == names.TVOJE:
                format_.setFontWeight(600)
            elif druh in (names.KOMENTAR, names.METODA):
                format_.setFontItalic(True)
            elif druh == names.NEZNAME:
                format_.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
                format_.setUnderlineColor(QColor(theme.CERVENA))
            self._formaty[druh] = format_

    def nastav_jmena(self, jmena: names.Jmena) -> None:
        if jmena != self.jmena:
            self.jmena = jmena
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        stav = names.Stav.z_cisla(self.previousBlockState())
        tokeny, novy_stav = names.rozloz_radek(text, stav, self.jmena)
        prevod = _prevod_na_utf16(text)
        for token in tokeny:
            format_ = self._formaty.get(token.druh)
            if format_ is not None:
                zacatek = prevod(token.zacatek)
                self.setFormat(zacatek, prevod(token.konec) - zacatek, format_)
        self.setCurrentBlockState(novy_stav.na_cislo())


def _prevod_na_utf16(text: str):
    """Qt počítá pozice v UTF-16, Python ve znacích. Liší se jen u emoji apod."""
    if all(ord(znak) <= 0xFFFF for znak in text):
        return lambda index: index
    pozice = [0]
    for znak in text:
        pozice.append(pozice[-1] + (2 if ord(znak) > 0xFFFF else 1))
    return lambda index: pozice[index]


class _CislaRadku(QWidget):
    def __init__(self, editor: EditorKodu):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self.editor.sirka_cisel_radku(), 0)

    def paintEvent(self, udalost) -> None:
        self.editor.vykresli_cisla_radku(udalost)


class EditorKodu(QPlainTextEdit):
    spustit = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFont(theme.pismo_kodu(12.5))
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.setMouseTracking(True)
        self.setStyleSheet(f"QPlainTextEdit {{ padding: 6px; background: {theme.POZADI_KODU}; }}")

        self.zvyraznovac = ZvyraznovacPythonu(self.document())
        self.hodnoty: dict[str, Promenna] = {}
        self._radek_chyby: int | None = None

        self._cisla = _CislaRadku(self)
        self.blockCountChanged.connect(self._aktualizuj_sirku)
        self.updateRequest.connect(self._aktualizuj_cisla)
        self.cursorPositionChanged.connect(self._aktualizuj_zvyrazneni)
        self._aktualizuj_sirku()

        self._casovac_jmen = QTimer(self)
        self._casovac_jmen.setSingleShot(True)
        self._casovac_jmen.setInterval(200)
        self._casovac_jmen.timeout.connect(self._prepocitej_jmena)
        self.textChanged.connect(self._po_zmene)
        self._aktualizuj_zvyrazneni()

    # ------------------------------------------------------------ obsah

    def nastav_kod(self, kod: str) -> None:
        self.setPlainText(kod)
        self._prepocitej_jmena()
        self.hodnoty = {}
        self.oznac_chybu(None)
        kurzor = self.textCursor()
        kurzor.movePosition(QTextCursor.MoveOperation.End)
        self.setTextCursor(kurzor)

    def kod(self) -> str:
        return self.toPlainText()

    def _po_zmene(self) -> None:
        self._casovac_jmen.start()
        if self._radek_chyby is not None:
            self.oznac_chybu(None)

    def _prepocitej_jmena(self) -> None:
        self.zvyraznovac.nastav_jmena(names.definovana_jmena(self.toPlainText()))

    # ------------------------------------------------------------ čísla řádků

    def sirka_cisel_radku(self) -> int:
        cifer = max(2, len(str(self.blockCount())))
        return 18 + self.fontMetrics().horizontalAdvance("9") * cifer

    def _aktualizuj_sirku(self) -> None:
        self.setViewportMargins(self.sirka_cisel_radku(), 0, 0, 0)

    def _aktualizuj_cisla(self, obdelnik: QRect, posun: int) -> None:
        if posun:
            self._cisla.scroll(0, posun)
        else:
            self._cisla.update(0, obdelnik.y(), self._cisla.width(), obdelnik.height())

    def resizeEvent(self, udalost) -> None:
        super().resizeEvent(udalost)
        okraje = self.contentsRect()
        self._cisla.setGeometry(QRect(okraje.left(), okraje.top(), self.sirka_cisel_radku(), okraje.height()))

    def vykresli_cisla_radku(self, udalost) -> None:
        malir = QPainter(self._cisla)
        malir.fillRect(udalost.rect(), QColor(theme.POZADI_KODU))
        blok = self.firstVisibleBlock()
        cislo = blok.blockNumber()
        nahore = round(self.blockBoundingGeometry(blok).translated(self.contentOffset()).top())
        dole = nahore + round(self.blockBoundingRect(blok).height())
        aktualni = self.textCursor().blockNumber()
        while blok.isValid() and nahore <= udalost.rect().bottom():
            if blok.isVisible() and dole >= udalost.rect().top():
                if cislo + 1 == self._radek_chyby:
                    malir.setPen(QColor(theme.CERVENA))
                elif cislo == aktualni:
                    malir.setPen(QColor(theme.TEXT))
                else:
                    malir.setPen(QColor("#4a5480"))
                malir.drawText(
                    0, nahore, self._cisla.width() - 8, self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight, str(cislo + 1),
                )
            blok = blok.next()
            nahore = dole
            dole = nahore + round(self.blockBoundingRect(blok).height())
            cislo += 1

    # ------------------------------------------------------------ zvýraznění řádků

    def oznac_chybu(self, radek: int | None) -> None:
        self._radek_chyby = radek
        self._aktualizuj_zvyrazneni()
        self._cisla.update()

    def jdi_na_radek(self, radek: int) -> None:
        blok = self.document().findBlockByNumber(max(0, radek - 1))
        if blok.isValid():
            kurzor = QTextCursor(blok)
            kurzor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
            self.setTextCursor(kurzor)
            self.centerCursor()
        self.setFocus()

    def _aktualizuj_zvyrazneni(self) -> None:
        vyber = []
        aktualni = QTextEdit.ExtraSelection()
        aktualni.format.setBackground(QColor(255, 255, 255, 10))
        aktualni.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        aktualni.cursor = self.textCursor()
        aktualni.cursor.clearSelection()
        vyber.append(aktualni)
        if self._radek_chyby:
            blok = self.document().findBlockByNumber(self._radek_chyby - 1)
            if blok.isValid():
                chyba = QTextEdit.ExtraSelection()
                chyba.format.setBackground(theme.barva(theme.CERVENA, 45))
                chyba.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                chyba.cursor = QTextCursor(blok)
                vyber.append(chyba)
        self.setExtraSelections(vyber)

    # ------------------------------------------------------------ vysvětlení pod myší

    def viewportEvent(self, udalost) -> bool:
        if udalost.type() == udalost.Type.ToolTip:
            text = self._vysvetleni_na(udalost.pos())
            if text:
                QToolTip.showText(udalost.globalPos(), text, self.viewport())
            else:
                QToolTip.hideText()
            return True
        return super().viewportEvent(udalost)

    def _vysvetleni_na(self, pozice) -> str | None:
        """Vysvětlí slovo na dané pozici (souřadnice ve viewportu)."""
        kurzor = self.cursorForPosition(pozice)
        obdelnik = self.cursorRect(kurzor)
        if abs(obdelnik.center().y() - pozice.y()) > obdelnik.height():
            return None
        blok = kurzor.block()
        sloupec = kurzor.positionInBlock()
        stav = names.Stav.z_cisla(blok.previous().userState() if blok.previous().isValid() else -1)
        tokeny, _ = names.rozloz_radek(blok.text(), stav, self.zvyraznovac.jmena)
        for token in tokeny:
            if token.zacatek <= sloupec <= token.konec and token.druh != names.OPERATOR:
                return self._text_vysvetleni(token)
        return None

    def _text_vysvetleni(self, token: names.Token) -> str:
        slovo = html.escape(token.text)
        barva = theme.BARVY_KODU.get(token.druh, theme.TEXT)
        nadpis = f'<b style="color:{barva}">{slovo}</b>'
        if token.druh == names.PYTHON:
            popis = slovnik.SLOVA.get(token.text, "Vestavěné slovo Pythonu.")
            return f"{nadpis} – slovo Pythonu<br>{html.escape(popis)}"
        if token.druh == names.METODA:
            popis = slovnik.METODY.get(token.text, "Metoda – funkce, která patří k hodnotě před tečkou.")
            return f'<b style="color:{barva}">.{slovo}()</b> – metoda Pythonu<br>{html.escape(popis)}'
        if token.druh == names.TVOJE:
            text = (
                f"{nadpis} – tvoje jméno<br>Tohle jméno vymýšlí programátor, tedy ty. Python mu nerozumí,"
                " jen si pod ním pamatuje hodnotu. Můžeš ho přejmenovat na cokoli, co dává smysl."
            )
            if hodnota := self.hodnoty.get(token.text):
                text += (
                    f"<br><br>Po posledním spuštění v něm bylo: <code>{html.escape(hodnota.popis)}</code>"
                    f" ({html.escape(cesky_typ(hodnota.typ))})"
                )
            return text
        if token.druh == names.NEZNAME:
            return (
                f"{nadpis} – neznámé jméno<br>Tohle jméno v programu nikde nevzniklo. Je to překlep? "
                f"Nové jméno vznikne, až do něj něco uložíš: <code>{slovo} = ...</code><br>"
                "A jestli je to text, patří do uvozovek."
            )
        if token.druh == names.TEXT:
            return "Text (str) – všechno v uvozovkách. Python ho nečte jako kód."
        if token.druh == names.CISLO:
            return "Číslo – celé (int), nebo desetinné s tečkou (float)."
        if token.druh == names.KOMENTAR:
            return "Komentář – poznámka pro lidi. Python ho přeskočí. (Ctrl+K nebo Ctrl+/ ho zapne či vypne)"
        return ""

    # ------------------------------------------------------------ klávesy

    def keyPressEvent(self, udalost: QKeyEvent) -> None:
        klavesa = udalost.key()
        ctrl = bool(udalost.modifiers() & Qt.KeyboardModifier.ControlModifier)

        if ctrl and klavesa in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.spustit.emit()
            return
        # Ctrl+K navíc, protože na české klávesnici se „/“ píše přes Shift.
        if ctrl and klavesa in (Qt.Key.Key_Slash, Qt.Key.Key_K):
            self._prepni_komentar()
            return
        if klavesa == Qt.Key.Key_Tab:
            if self.textCursor().hasSelection():
                self._odsad_vyber(True)
            else:
                self.insertPlainText(ODSAZENI)
            return
        if klavesa == Qt.Key.Key_Backtab:
            self._odsad_vyber(False)
            return
        if klavesa in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._novy_radek()
            return
        if klavesa == Qt.Key.Key_Backspace and self._smaz_odsazeni():
            return
        super().keyPressEvent(udalost)

    def _novy_radek(self) -> None:
        kurzor = self.textCursor()
        radek = kurzor.block().text()[: kurzor.positionInBlock()]
        odsazeni = radek[: len(radek) - len(radek.lstrip(" "))]
        bez_komentare = radek.split("#")[0].rstrip()
        if bez_komentare.endswith(":"):
            odsazeni += ODSAZENI
        kurzor.insertText("\n" + odsazeni)
        self.ensureCursorVisible()

    def _smaz_odsazeni(self) -> bool:
        kurzor = self.textCursor()
        if kurzor.hasSelection():
            return False
        pred = kurzor.block().text()[: kurzor.positionInBlock()]
        if not pred or pred.strip(" "):
            return False
        pocet = len(pred) % 4 or 4
        for _ in range(pocet):
            kurzor.deletePreviousChar()
        return True

    def _vybrane_bloky(self):
        kurzor = self.textCursor()
        prvni = self.document().findBlock(kurzor.selectionStart())
        posledni = self.document().findBlock(kurzor.selectionEnd())
        if kurzor.hasSelection() and posledni.position() == kurzor.selectionEnd() and posledni != prvni:
            posledni = posledni.previous()
        blok = prvni
        while blok.isValid():
            yield blok
            if blok == posledni:
                break
            blok = blok.next()

    def _odsad_vyber(self, dovnitr: bool) -> None:
        kurzor = self.textCursor()
        kurzor.beginEditBlock()
        for blok in list(self._vybrane_bloky()):
            upravovac = QTextCursor(blok)
            if dovnitr:
                upravovac.insertText(ODSAZENI)
            else:
                mezer = len(blok.text()) - len(blok.text().lstrip(" "))
                for _ in range(min(4, mezer)):
                    upravovac.deleteChar()
        kurzor.endEditBlock()

    def _prepni_komentar(self) -> None:
        bloky = [b for b in self._vybrane_bloky() if b.text().strip()]
        if not bloky:
            return
        zakomentovat = not all(b.text().lstrip().startswith("#") for b in bloky)
        kurzor = self.textCursor()
        kurzor.beginEditBlock()
        for blok in bloky:
            text = blok.text()
            mezer = len(text) - len(text.lstrip())
            upravovac = QTextCursor(blok)
            upravovac.setPosition(blok.position() + mezer)
            if zakomentovat:
                upravovac.insertText("# ")
            else:
                delka = 2 if text[mezer:].startswith("# ") else 1
                upravovac.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, delka)
                upravovac.removeSelectedText()
        kurzor.endEditBlock()
