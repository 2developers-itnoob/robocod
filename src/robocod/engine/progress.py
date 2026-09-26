"""Postup hráče: vyřešené úlohy, hvězdičky, XP, hodnosti a uložený kód.

Ukládá se do JSON souboru v datové složce uživatele. Cestu jde změnit
proměnnou prostředí ROBOCOD_DATA (hodí se pro testy).
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from robocod.engine.content import Kapitola, Obsah, Uloha

HODNOSTI = [
    (0, "Kadet"),
    (300, "Technik"),
    (800, "Inženýr"),
    (1500, "Navigátor"),
    (2500, "Kapitán"),
]
XP_ZA_VYRESENI = 100
XP_BEZ_NAPOVEDY = 50
XP_ZA_BONUS = 75

HVEZDA_VYRESENO = 1
HVEZDA_BEZ_NAPOVEDY = 2
HVEZDA_BONUS = 3

# Stavy kapitoly
ZAMCENA = "zamcena"
DOSTUPNA = "dostupna"
ROZPRACOVANA = "rozpracovana"
HOTOVA = "hotova"
PRIPRAVUJEME = "pripravujeme"


@dataclass
class Odmena:
    xp: int = 0
    nove_hvezdy: list[int] = field(default_factory=list)
    nova_hodnost: str | None = None
    nove_pojmy: list[str] = field(default_factory=list)


def vychozi_slozka_dat() -> Path:
    if vlastni := os.environ.get("ROBOCOD_DATA"):
        return Path(vlastni)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / "Robocod"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Robocod"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "robocod"


def hodnost_pro(xp: int) -> str:
    return [nazev for hranice, nazev in HODNOSTI if xp >= hranice][-1]


class Postup:
    VERZE = 1

    def __init__(self, soubor: Path | None = None):
        self.soubor = Path(soubor or vychozi_slozka_dat() / "postup.json")
        self.data = self._nacti()

    # ------------------------------------------------------------ soubor

    def _prazdna_data(self) -> dict:
        return {
            "verze": self.VERZE,
            "xp": 0,
            "ulohy": {},
            "pojmy": [],
            "simulator_kod": None,
            "nastaveni": {"animace": True},
        }

    def _nacti(self) -> dict:
        data = self._prazdna_data()
        if not self.soubor.exists():
            return data
        try:
            nactena = json.loads(self.soubor.read_text(encoding="utf-8"))
            if not isinstance(nactena, dict):
                raise ValueError("postup není objekt")
        except (ValueError, OSError):
            # Poškozený soubor nezahazujeme, jen ho odložíme stranou.
            self.soubor.replace(self.soubor.with_suffix(".poskozeny.json"))
            return data
        data.update(nactena)
        data["nastaveni"] = {**self._prazdna_data()["nastaveni"], **data.get("nastaveni", {})}
        return data

    def uloz(self) -> None:
        self.soubor.parent.mkdir(parents=True, exist_ok=True)
        docasny = self.soubor.with_suffix(".tmp")
        docasny.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        docasny.replace(self.soubor)

    # ------------------------------------------------------------ úlohy

    def _uloha(self, klic: str) -> dict:
        return self.data["ulohy"].setdefault(klic, {"vyresena": False, "hvezdy": [], "napovedy": 0, "kod": None})

    def je_vyresena(self, klic: str) -> bool:
        return bool(self.data["ulohy"].get(klic, {}).get("vyresena"))

    def hvezdy(self, klic: str) -> set[int]:
        return set(self.data["ulohy"].get(klic, {}).get("hvezdy", []))

    def kod(self, klic: str) -> str | None:
        return self.data["ulohy"].get(klic, {}).get("kod")

    def uloz_kod(self, klic: str, kod: str) -> None:
        self._uloha(klic)["kod"] = kod
        self.uloz()

    def pouzite_napovedy(self, klic: str) -> int:
        return self.data["ulohy"].get(klic, {}).get("napovedy", 0)

    def zaznamenej_napovedu(self, klic: str, pocet: int) -> None:
        zaznam = self._uloha(klic)
        zaznam["napovedy"] = max(zaznam["napovedy"], pocet)
        self.uloz()

    def _pridej(self, odmena: Odmena, xp: int, hvezda: int, zaznam: dict) -> None:
        odmena.xp += xp
        odmena.nove_hvezdy.append(hvezda)
        zaznam["hvezdy"] = sorted(set(zaznam["hvezdy"]) | {hvezda})

    def zaznamenej_vyreseni(self, uloha: Uloha) -> Odmena | None:
        """Vrací odměnu, nebo None, když už byla úloha vyřešená dřív."""
        zaznam = self._uloha(uloha.klic)
        if zaznam["vyresena"]:
            return None
        hodnost_pred = self.hodnost()
        odmena = Odmena()
        zaznam["vyresena"] = True
        self._pridej(odmena, XP_ZA_VYRESENI, HVEZDA_VYRESENO, zaznam)
        if zaznam["napovedy"] == 0:
            self._pridej(odmena, XP_BEZ_NAPOVEDY, HVEZDA_BEZ_NAPOVEDY, zaznam)
        odmena.nove_pojmy = [p for p in uloha.kodex if p not in self.data["pojmy"]]
        self.data["pojmy"].extend(odmena.nove_pojmy)
        self._dokonci(odmena, hodnost_pred)
        return odmena

    def zaznamenej_bonus(self, uloha: Uloha) -> Odmena | None:
        zaznam = self._uloha(uloha.klic)
        if HVEZDA_BONUS in zaznam["hvezdy"]:
            return None
        hodnost_pred = self.hodnost()
        odmena = Odmena()
        self._pridej(odmena, XP_ZA_BONUS, HVEZDA_BONUS, zaznam)
        self._dokonci(odmena, hodnost_pred)
        return odmena

    def _dokonci(self, odmena: Odmena, hodnost_pred: str) -> None:
        self.data["xp"] += odmena.xp
        if self.hodnost() != hodnost_pred:
            odmena.nova_hodnost = self.hodnost()
        self.uloz()

    # ------------------------------------------------------------ souhrny

    @property
    def xp(self) -> int:
        return self.data["xp"]

    def hodnost(self) -> str:
        return hodnost_pro(self.xp)

    def dalsi_hodnost(self) -> tuple[str, int] | None:
        for hranice, nazev in HODNOSTI:
            if hranice > self.xp:
                return nazev, hranice
        return None

    def hranice_hodnosti(self) -> int:
        return [hranice for hranice, _ in HODNOSTI if self.xp >= hranice][-1]

    def celkem_hvezd(self) -> int:
        return sum(len(z.get("hvezdy", [])) for z in self.data["ulohy"].values())

    @property
    def odemcene_pojmy(self) -> list[str]:
        return list(self.data["pojmy"])

    # ------------------------------------------------------------ odemykání

    def je_odemcena(self, obsah: Obsah, uloha: Uloha) -> bool:
        vsechny = obsah.vsechny_ulohy()
        index = vsechny.index(uloha)
        return index == 0 or self.je_vyresena(vsechny[index - 1].klic) or self.je_vyresena(uloha.klic)

    def aktualni_uloha(self, obsah: Obsah) -> Uloha | None:
        """První nevyřešená úloha – ta, na které hráč právě je."""
        return next((u for u in obsah.vsechny_ulohy() if not self.je_vyresena(u.klic)), None)

    def stav_kapitoly(self, obsah: Obsah, kapitola: Kapitola) -> str:
        if kapitola.pripravujeme:
            return PRIPRAVUJEME
        vyreseno = self.vyreseno_v_kapitole(kapitola)
        if vyreseno == len(kapitola.ulohy):
            return HOTOVA
        if vyreseno:
            return ROZPRACOVANA
        return DOSTUPNA if self.je_odemcena(obsah, kapitola.ulohy[0]) else ZAMCENA

    def vyreseno_v_kapitole(self, kapitola: Kapitola) -> int:
        return sum(self.je_vyresena(u.klic) for u in kapitola.ulohy)

    # ------------------------------------------------------------ ostatní

    @property
    def simulator_kod(self) -> str | None:
        return self.data.get("simulator_kod")

    @simulator_kod.setter
    def simulator_kod(self, kod: str) -> None:
        self.data["simulator_kod"] = kod
        self.uloz()

    def nastaveni(self, klic: str):
        return self.data["nastaveni"].get(klic)

    def nastav(self, klic: str, hodnota) -> None:
        self.data["nastaveni"][klic] = hodnota
        self.uloz()
