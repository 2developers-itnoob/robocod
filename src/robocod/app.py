"""Spuštění hry."""

from __future__ import annotations

import sys

from robocod.engine.runner import PREPINAC_HARNESS


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    if len(argv) > 2 and argv[1] == PREPINAC_HARNESS:
        # Zabalená aplikace spouští kód hráče sama sebou, viz runner._prikaz().
        from robocod.engine import _harness

        return _harness.main(argv[2])

    from PySide6.QtWidgets import QApplication, QMessageBox

    from robocod.engine.content import ObsahChyba, nacti_obsah
    from robocod.engine.progress import Postup
    from robocod.ui import theme
    from robocod.ui.kresby import ikona_aplikace
    from robocod.ui.main_window import HlavniOkno

    aplikace = QApplication(argv)
    aplikace.setApplicationName("Robocod")
    aplikace.setDesktopFileName("robocod")
    aplikace.setStyle("Fusion")
    aplikace.setStyleSheet(theme.STYL)
    aplikace.setWindowIcon(ikona_aplikace())

    if len(argv) > 2 and argv[1] == "--ulozit-ikonu":
        # Pro zástupce na ploše (Linux .desktop soubor potřebuje ikonu jako soubor).
        ikona_aplikace().pixmap(256, 256).save(argv[2])
        return 0

    try:
        obsah = nacti_obsah()
    except ObsahChyba as chyba:
        QMessageBox.critical(None, "Robocod", f"Nepodařilo se načíst úlohy:\n\n{chyba}")
        return 1

    okno = HlavniOkno(obsah, Postup())
    okno.resize(1360, 860)
    okno.show()
    return aplikace.exec()


if __name__ == "__main__":
    sys.exit(main())
