"""Načítání kapitol a úloh ze složky ``content``.

Úlohy jsou data, ne kód hry. Každá úloha je složka:

    content/01_mustek/03_jmeno_lode/
        uloha.toml   zadání, příběh, nápovědy, testy, bonus
        start.py     kód, který hráč dostane na začátku
        reseni.py    vzorové řešení (ověřují ho automatické testy)

Popis formátu je v CONTRIBUTING.md.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

VYCHOZI_SLOZKA = Path(__file__).resolve().parent.parent / "content"


class ObsahChyba(Exception):
    """Chyba v souborech s úlohami."""


@dataclass
class Test:
    vstupy: list[str] = field(default_factory=list)
    nastav: dict = field(default_factory=dict)
    vystup: str | None = None
    vystup_zacina: str | None = None
    vystup_obsahuje: list[str] = field(default_factory=list)
    promenne: dict = field(default_factory=dict)


@dataclass
class Pozadavky:
    pouzij: list[str] = field(default_factory=list)
    nepouzij: list[str] = field(default_factory=list)
    musi_obsahovat_text: list[str] = field(default_factory=list)
    nesmi_obsahovat_text: list[str] = field(default_factory=list)
    min_komentaru: int = 0

    def spoj(self, dalsi: Pozadavky) -> Pozadavky:
        return Pozadavky(
            pouzij=self.pouzij + [p for p in dalsi.pouzij if p not in self.pouzij],
            nepouzij=self.nepouzij + dalsi.nepouzij,
            musi_obsahovat_text=self.musi_obsahovat_text + dalsi.musi_obsahovat_text,
            nesmi_obsahovat_text=self.nesmi_obsahovat_text + dalsi.nesmi_obsahovat_text,
            min_komentaru=max(self.min_komentaru, dalsi.min_komentaru),
        )


@dataclass
class Bonus:
    popis: str
    prejmenuj: str | None = None
    testy: list[Test] = field(default_factory=list)
    pozadavky: Pozadavky = field(default_factory=Pozadavky)


@dataclass
class Uloha:
    id: str
    kapitola_id: str
    poradi: int
    nazev: str
    pribeh: str
    zadani: str
    napovedy: list[str]
    kodex: list[str]
    testy: list[Test]
    pozadavky: Pozadavky
    bonus: Bonus | None
    start_kod: str
    reseni_kod: str | None
    slozka: Path

    @property
    def klic(self) -> str:
        return f"{self.kapitola_id}/{self.id}"

    @property
    def pouziva_vstupy(self) -> bool:
        testy = self.testy + (self.bonus.testy if self.bonus else [])
        return any(t.vstupy for t in testy)


@dataclass
class Kapitola:
    id: str
    poradi: int
    nazev: str
    popis: str
    ulohy: list[Uloha]
    pripravujeme: bool = False


@dataclass
class PojemKodexu:
    id: str
    nazev: str
    vysvetleni: str
    priklad: str = ""


@dataclass
class Obsah:
    kapitoly: list[Kapitola]
    kodex: dict[str, PojemKodexu]

    def vsechny_ulohy(self) -> list[Uloha]:
        return [uloha for kapitola in self.kapitoly for uloha in kapitola.ulohy]

    def uloha(self, klic: str) -> Uloha | None:
        return next((u for u in self.vsechny_ulohy() if u.klic == klic), None)

    def kapitola(self, kapitola_id: str) -> Kapitola | None:
        return next((k for k in self.kapitoly if k.id == kapitola_id), None)

    def dalsi_uloha(self, uloha: Uloha) -> Uloha | None:
        vsechny = self.vsechny_ulohy()
        index = vsechny.index(uloha)
        return vsechny[index + 1] if index + 1 < len(vsechny) else None

    def poradi_pojmu(self) -> list[str]:
        """Pojmy kodexu v pořadí, v jakém se v úlohách odemykají."""
        poradi: list[str] = []
        for uloha in self.vsechny_ulohy():
            poradi.extend(p for p in uloha.kodex if p not in poradi)
        poradi.extend(p for p in self.kodex if p not in poradi)
        return poradi


_RE_PORADI = re.compile(r"^(\d+)_(.+)$")


def _poradi_a_id(slozka: Path) -> tuple[int, str]:
    shoda = _RE_PORADI.match(slozka.name)
    if not shoda:
        raise ObsahChyba(f"{slozka}: název složky musí začínat pořadím, např. 01_mustek")
    return int(shoda.group(1)), shoda.group(2)


def _nacti_toml(soubor: Path) -> dict:
    try:
        with open(soubor, "rb") as f:
            return tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ObsahChyba(f"{soubor}: {e}") from e


def _vytvor(trida, data: dict, soubor: Path, co: str):
    znama = {f.name for f in fields(trida)}
    nezname = set(data) - znama
    if nezname:
        raise ObsahChyba(f"{soubor}: neznámé položky v {co}: {', '.join(sorted(nezname))}")
    try:
        return trida(**data)
    except TypeError as e:
        raise ObsahChyba(f"{soubor}: {co}: {e}") from e


def _nacti_testy(seznam: list, soubor: Path) -> list[Test]:
    testy = []
    for data in seznam:
        test = _vytvor(Test, data, soubor, "testu")
        test.vstupy = [str(v) for v in test.vstupy]
        testy.append(test)
    return testy


def _nacti_ulohu(slozka: Path, kapitola_id: str) -> Uloha:
    poradi, uloha_id = _poradi_a_id(slozka)
    soubor = slozka / "uloha.toml"
    if not soubor.exists():
        raise ObsahChyba(f"{slozka}: chybí uloha.toml")
    data = _nacti_toml(soubor)

    for povinne in ("nazev", "zadani", "testy"):
        if povinne not in data:
            raise ObsahChyba(f"{soubor}: chybí povinná položka '{povinne}'")
    start = slozka / "start.py"
    if not start.exists():
        raise ObsahChyba(f"{slozka}: chybí start.py")
    reseni = slozka / "reseni.py"

    bonus = None
    if "bonus" in data:
        bonus_data = dict(data["bonus"])
        bonus = Bonus(
            popis=bonus_data.pop("popis", ""),
            prejmenuj=bonus_data.pop("prejmenuj", None),
            testy=_nacti_testy(bonus_data.pop("testy", []), soubor),
            pozadavky=_vytvor(Pozadavky, bonus_data.pop("pozadavky", {}), soubor, "bonus.pozadavky"),
        )
        if bonus_data:
            raise ObsahChyba(f"{soubor}: neznámé položky v bonusu: {', '.join(sorted(bonus_data))}")

    znama = {"nazev", "pribeh", "zadani", "napovedy", "kodex", "testy", "pozadavky", "bonus"}
    if nezname := set(data) - znama:
        raise ObsahChyba(f"{soubor}: neznámé položky: {', '.join(sorted(nezname))}")

    return Uloha(
        id=uloha_id,
        kapitola_id=kapitola_id,
        poradi=poradi,
        nazev=data["nazev"],
        pribeh=data.get("pribeh", "").strip(),
        zadani=data["zadani"].strip(),
        napovedy=[n.strip() for n in data.get("napovedy", [])],
        kodex=list(data.get("kodex", [])),
        testy=_nacti_testy(data["testy"], soubor),
        pozadavky=_vytvor(Pozadavky, data.get("pozadavky", {}), soubor, "pozadavky"),
        bonus=bonus,
        start_kod=start.read_text(encoding="utf-8"),
        reseni_kod=reseni.read_text(encoding="utf-8") if reseni.exists() else None,
        slozka=slozka,
    )


def nacti_obsah(slozka: Path | None = None) -> Obsah:
    slozka = Path(slozka or VYCHOZI_SLOZKA)
    kapitoly = []
    for slozka_kapitoly in sorted(p for p in slozka.iterdir() if p.is_dir()):
        poradi, kapitola_id = _poradi_a_id(slozka_kapitoly)
        soubor = slozka_kapitoly / "kapitola.toml"
        if not soubor.exists():
            raise ObsahChyba(f"{slozka_kapitoly}: chybí kapitola.toml")
        data = _nacti_toml(soubor)
        ulohy = [
            _nacti_ulohu(slozka_ulohy, kapitola_id)
            for slozka_ulohy in sorted(p for p in slozka_kapitoly.iterdir() if p.is_dir())
            if not slozka_ulohy.name.startswith(("_", "."))
        ]
        kapitoly.append(
            Kapitola(
                id=kapitola_id,
                poradi=poradi,
                nazev=data["nazev"],
                popis=data.get("popis", "").strip(),
                ulohy=ulohy,
                pripravujeme=bool(data.get("pripravujeme", False)) or not ulohy,
            )
        )

    kodex = {}
    soubor_kodexu = slozka / "kodex.toml"
    if soubor_kodexu.exists():
        for pojem_id, data in _nacti_toml(soubor_kodexu).items():
            pojem = _vytvor(PojemKodexu, {"id": pojem_id, **data}, soubor_kodexu, f"pojmu {pojem_id}")
            pojem.vysvetleni = pojem.vysvetleni.strip()
            pojem.priklad = pojem.priklad.strip("\n")
            kodex[pojem_id] = pojem

    obsah = Obsah(kapitoly, kodex)
    for uloha in obsah.vsechny_ulohy():
        for pojem_id in uloha.kodex:
            if pojem_id not in kodex:
                raise ObsahChyba(f"{uloha.slozka}: pojem '{pojem_id}' není v kodex.toml")
    return obsah
