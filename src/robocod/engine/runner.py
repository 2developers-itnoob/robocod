"""Spuštění kódu hráče v odděleném procesu s časovým limitem.

Díky odděleném procesu nekonečný cyklus nezasekne hru a program hráče
nevidí nic z jejího vnitřku.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

LIMIT_S = 3.0
PREPINAC_HARNESS = "--robocod-harness"


@dataclass
class Promenna:
    typ: str
    popis: str
    hodnota: object = None
    ma_hodnotu: bool = False


@dataclass
class ChybaBehu:
    typ: str
    zprava: str = ""
    radek: int | None = None
    sloupec: int | None = None
    jmeno: str | None = None
    text_radku: str | None = None


@dataclass
class VysledekBehu:
    vystup: str = ""
    promenne: dict[str, Promenna] = field(default_factory=dict)
    chyba: ChybaBehu | None = None
    vstupy: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.chyba is None


def _prikaz() -> list[str]:
    if getattr(sys, "frozen", False):
        # Zabalená aplikace (PyInstaller) nemá samostatný interpret,
        # spouští sama sebe s přepínačem, viz app.main().
        return [sys.executable, PREPINAC_HARNESS]
    return [sys.executable, "-I", str(Path(__file__).with_name("_harness.py"))]


def spust_kod(
    kod: str,
    vstupy: list[str] | tuple[str, ...] = (),
    nastav: dict | None = None,
    limit_s: float = LIMIT_S,
) -> VysledekBehu:
    vstupy = [str(v) for v in vstupy]
    with tempfile.TemporaryDirectory(prefix="robocod_") as docasna:
        slozka = Path(docasna)
        soubor_vysledku = slozka / "vysledek.json"
        soubor_zadani = slozka / "zadani.json"
        soubor_zadani.write_text(
            json.dumps(
                {"kod": kod, "vstupy": vstupy, "nastav": nastav or {}, "vysledek": str(soubor_vysledku)},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        priznaky = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        with open(slozka / "stderr.txt", "wb") as chybovy_vystup:
            try:
                subprocess.run(
                    [*_prikaz(), str(soubor_zadani)],
                    cwd=slozka,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=chybovy_vystup,
                    timeout=limit_s,
                    creationflags=priznaky,
                )
            except subprocess.TimeoutExpired:
                return VysledekBehu(chyba=ChybaBehu("CasovyLimit", f"{limit_s:g}"), vstupy=vstupy)

        if not soubor_vysledku.exists():
            detail = (slozka / "stderr.txt").read_text(encoding="utf-8", errors="replace")
            return VysledekBehu(chyba=ChybaBehu("PadInterpretu", detail[-500:]), vstupy=vstupy)
        data = json.loads(soubor_vysledku.read_text(encoding="utf-8"))

    chyba = ChybaBehu(**data["chyba"]) if data["chyba"] else None
    promenne = {jmeno: Promenna(**zaznam) for jmeno, zaznam in data["promenne"].items()}
    return VysledekBehu(vystup=data["vystup"], promenne=promenne, chyba=chyba, vstupy=vstupy)
