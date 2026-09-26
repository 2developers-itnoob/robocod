"""Kouřový test rozhraní: okno se otevře, úloha jde vyřešit a odměna se zobrazí."""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def aplikace():
    return QApplication.instance() or QApplication([])


def test_projiti_prvni_ulohy(aplikace, obsah):
    from robocod.engine.progress import Postup
    from robocod.ui.main_window import HlavniOkno
    from robocod.ui.task_view import spocitej

    postup = Postup()
    okno = HlavniOkno(obsah, postup)
    okno.show()
    uloha = obsah.vsechny_ulohy()[0]

    okno.otevri_ulohu(uloha.klic)
    obrazovka = okno.obrazovka_ulohy
    assert obrazovka.editor.kod() == uloha.start_kod

    obrazovka.zobraz_vysledek(spocitej(uloha, uloha.start_kod, [], False))
    assert not postup.je_vyresena(uloha.klic)
    assert obrazovka.zpetna_vazba.isVisible()

    obrazovka.editor.nastav_kod(uloha.reseni_kod)
    obrazovka.zobraz_vysledek(spocitej(uloha, uloha.reseni_kod, [], False))
    assert postup.je_vyresena(uloha.klic)
    assert obrazovka.uspech.isVisible()

    okno.ukaz_domov()
    okno.otevri_simulator()
    obrazovka.zobraz_vysledek(spocitej(None, 'print("ahoj")', [], False))
    assert "ahoj" in obrazovka.vystup.toPlainText()
    okno.close()


def test_zamcena_uloha_nejde_otevrit(aplikace, obsah):
    from robocod.engine.progress import Postup
    from robocod.ui.main_window import HlavniOkno

    okno = HlavniOkno(obsah, Postup())
    okno.otevri_ulohu(obsah.vsechny_ulohy()[5].klic)
    assert okno.zasobnik.currentWidget() is okno.domov
    okno.close()


def test_rozdeleni_odpovedi():
    from robocod.ui.task_view import rozdel_vstupy

    assert rozdel_vstupy("") == []
    assert rozdel_vstupy("Jana; 12") == ["Jana", "12"]
    assert rozdel_vstupy("80; 10; ") == ["80", "10", ""]


def test_editor_komentar_odsazeni_a_vysvetleni(aplikace):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    from robocod.ui.editor import EditorKodu

    editor = EditorKodu()
    editor.resize(600, 300)
    editor.show()
    editor.nastav_kod('print("POPLACH!")')

    def stisk(klavesa, modifikatory=Qt.KeyboardModifier.NoModifier):
        editor.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, klavesa, modifikatory))

    stisk(Qt.Key.Key_Slash, Qt.KeyboardModifier.ControlModifier)
    assert editor.kod() == '# print("POPLACH!")'
    stisk(Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    assert editor.kod() == 'print("POPLACH!")'

    editor.nastav_kod("if palivo > 5:")
    stisk(Qt.Key.Key_Return)
    assert editor.kod() == "if palivo > 5:\n    "

    editor.nastav_kod("zbyvajici_palivo = 5\nprint(zbyvajici_palivo)")
    editor._prepocitej_jmena()
    blok = editor.document().findBlockByNumber(1)
    kurzor = editor.textCursor()
    kurzor.setPosition(blok.position() + 8)
    pozice = editor.cursorRect(kurzor).center()
    assert "tvoje jméno" in editor._vysvetleni_na(pozice)
    kurzor.setPosition(blok.position() + 2)
    assert "slovo Pythonu" in editor._vysvetleni_na(editor.cursorRect(kurzor).center())
