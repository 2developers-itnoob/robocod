"""Kontrola, jestli kód hráče splňuje úlohu.

Kontrola má dvě části:
- testy: kód se spustí (třeba s různými odpověďmi pro input) a porovná se
  výpis a hodnoty proměnných,
- požadavky: kód se prohlédne, jestli používá, co má (třeba `elif`).

Všechny zprávy jsou psané pro začátečníka a používají jednoduchý markdown
(`kód`, **tučně**, bloky ```).
"""

from __future__ import annotations

import ast
import io
import keyword
import math
import re
import tokenize
import unicodedata
from dataclasses import dataclass
from typing import Callable

from robocod.engine.content import Pozadavky, Test, Uloha
from robocod.engine.errors import PratelskaChyba, cesky_typ, preloz_chybu
from robocod.engine.names import definovana_jmena
from robocod.engine.runner import Promenna, VysledekBehu, spust_kod

Spoustec = Callable[..., VysledekBehu]

_CHYBY_PRO_VSECHNY_TESTY = {"SyntaxError", "IndentationError", "TabError", "CasovyLimit"}
MAX_RADKU_UKAZKY = 25


@dataclass
class VysledekTestu:
    ok: bool
    popis: str
    zprava: str = ""
    beh: VysledekBehu | None = None
    chyba: PratelskaChyba | None = None


@dataclass
class VysledekPozadavku:
    ok: bool
    popis: str


@dataclass
class VysledekKontroly:
    testy: list[VysledekTestu]
    pozadavky: list[VysledekPozadavku]

    @property
    def ok(self) -> bool:
        return all(t.ok for t in self.testy) and all(p.ok for p in self.pozadavky)

    def prvni_problem(self) -> str | None:
        for test in self.testy:
            if not test.ok:
                return test.zprava
        chybi = [p.popis for p in self.pozadavky if not p.ok]
        if chybi:
            return "Program funguje, ale ještě chybí:\n" + "\n".join(f"- {p}" for p in chybi)
        return None


def zkontroluj_ulohu(uloha: Uloha, kod: str, spoustec: Spoustec = spust_kod) -> VysledekKontroly:
    prejmenovane = uloha.bonus.prejmenuj if uloha.bonus else None
    return zkontroluj(kod, uloha.testy, uloha.pozadavky, prejmenovane, spoustec)


def zkontroluj_bonus(uloha: Uloha, kod: str, spoustec: Spoustec = spust_kod) -> VysledekKontroly:
    bonus = uloha.bonus
    if bonus is None:
        raise ValueError(f"Úloha {uloha.klic} nemá bonus")
    kontrola = zkontroluj(
        kod,
        bonus.testy or uloha.testy,
        uloha.pozadavky.spoj(bonus.pozadavky),
        bonus.prejmenuj,
        spoustec,
    )
    if bonus.prejmenuj:
        prejmenovano = bonus.prejmenuj not in definovana_jmena(kod).tvoje
        kontrola.pozadavky.insert(
            0, VysledekPozadavku(prejmenovano, f"Přejmenuj `{bonus.prejmenuj}` na jiné jméno")
        )
    return kontrola


def zkontroluj(
    kod: str,
    testy: list[Test],
    pozadavky: Pozadavky,
    prejmenovane: str | None = None,
    spoustec: Spoustec = spust_kod,
) -> VysledekKontroly:
    vysledky = []
    for poradi, test in enumerate(testy, 1):
        beh = spoustec(kod, test.vstupy, test.nastav)
        vysledky.append(vyhodnot_test(test, beh, kod, poradi, len(testy), prejmenovane))
        if beh.chyba and beh.chyba.typ in _CHYBY_PRO_VSECHNY_TESTY:
            for dalsi_poradi in range(poradi + 1, len(testy) + 1):
                vysledky.append(
                    VysledekTestu(
                        False,
                        popis_testu(testy[dalsi_poradi - 1], dalsi_poradi, len(testy)),
                        "Nejdřív oprav chybu z prvního testu.",
                    )
                )
            break
    return VysledekKontroly(vysledky, zkontroluj_pozadavky(kod, pozadavky))


def popis_testu(test: Test, poradi: int, celkem: int) -> str:
    casti = [f"Test {poradi}/{celkem}" if celkem > 1 else "Test"]
    if test.nastav:
        casti.append("nastaví " + ", ".join(f"{k} = {v!r}" for k, v in test.nastav.items()))
    if test.vstupy:
        casti.append("odpovědi: " + ", ".join(f"„{v}“" for v in test.vstupy))
    return " · ".join(casti)


def normalizuj(text: str) -> str:
    radky = [r.rstrip() for r in text.replace("\r\n", "\n").split("\n")]
    while radky and not radky[-1]:
        radky.pop()
    return "\n".join(radky)


def vyhodnot_test(
    test: Test,
    beh: VysledekBehu,
    kod: str,
    poradi: int = 1,
    celkem: int = 1,
    prejmenovane: str | None = None,
) -> VysledekTestu:
    popis = popis_testu(test, poradi, celkem)
    if beh.chyba:
        chyba = preloz_chybu(beh.chyba, kod, test.vstupy)
        return VysledekTestu(False, popis, f"**{chyba.nadpis}**\n\n{chyba.vysvetleni}", beh, chyba)

    vystup = normalizuj(beh.vystup)
    problemy = []
    if test.vystup is not None:
        ocekavano = normalizuj(test.vystup)
        if vystup != ocekavano:
            problemy.append(popis_rozdilu(ocekavano, vystup))
    if test.vystup_zacina is not None:
        ocekavano = normalizuj(test.vystup_zacina)
        zacatek = "\n".join(vystup.split("\n")[: ocekavano.count("\n") + 1])
        if zacatek != ocekavano:
            problemy.append(popis_rozdilu(ocekavano, zacatek))
    for kus in test.vystup_obsahuje:
        if kus not in beh.vystup:
            problemy.append(f"Ve výpisu chybí `{kus}`.")
    for jmeno, ocekavana in test.promenne.items():
        if problem := _zkontroluj_promennou(jmeno, ocekavana, beh.promenne, prejmenovane, set(test.promenne)):
            problemy.append(problem)

    if problemy:
        return VysledekTestu(False, popis, "\n\n".join(problemy), beh)
    return VysledekTestu(True, popis, "", beh)


def _ukazka(text: str) -> str:
    radky = text.split("\n")
    if len(radky) > MAX_RADKU_UKAZKY:
        radky = radky[:MAX_RADKU_UKAZKY] + ["…"]
    return "```\n" + "\n".join(radky) + "\n```"


def _bez_diakritiky(text: str) -> str:
    return "".join(z for z in unicodedata.normalize("NFD", text) if not unicodedata.combining(z))


def popis_rozdilu(ocekavano: str, skutecnost: str) -> str:
    if not skutecnost.strip():
        return f"Program nic nevypsal. Palubní počítač čekal tenhle výpis:\n\n{_ukazka(ocekavano)}"

    if ocekavano.lower() == skutecnost.lower():
        tip = "Liší se jen **velká a malá písmena**."
    elif re.sub(r"\s+", "", ocekavano) == re.sub(r"\s+", "", skutecnost):
        tip = "Liší se jen **mezery nebo zalomení řádků**."
    elif _bez_diakritiky(ocekavano) == _bez_diakritiky(skutecnost):
        tip = "Liší se jen **háčky a čárky**."
    else:
        radky_o = ocekavano.split("\n")
        radky_s = skutecnost.split("\n")
        tip = ""
        for cislo, (radek_o, radek_s) in enumerate(zip(radky_o, radky_s), 1):
            if radek_o != radek_s:
                tip = f"První rozdíl je na **{cislo}. řádku** výpisu."
                break
        if not tip:
            tip = "Ve výpisu **chybí řádky**." if len(radky_s) < len(radky_o) else "Ve výpisu jsou **řádky navíc**."

    return (
        f"Výpis se liší od toho, co palubní počítač čekal. {tip}\n\n"
        f"Očekávaný výpis:\n\n{_ukazka(ocekavano)}\n\nTvůj výpis:\n\n{_ukazka(skutecnost)}"
    )


def _stejne(ocekavana: object, skutecna: object) -> bool:
    if isinstance(ocekavana, bool) or isinstance(skutecna, bool):
        return type(ocekavana) is type(skutecna) and ocekavana == skutecna
    if isinstance(ocekavana, int) and isinstance(skutecna, int):
        return ocekavana == skutecna
    if isinstance(ocekavana, float) and isinstance(skutecna, (int, float)):
        return math.isclose(ocekavana, skutecna, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(ocekavana, list) and isinstance(skutecna, list):
        return len(ocekavana) == len(skutecna) and all(_stejne(o, s) for o, s in zip(ocekavana, skutecna))
    if isinstance(ocekavana, dict) and isinstance(skutecna, dict):
        return ocekavana.keys() == skutecna.keys() and all(_stejne(v, skutecna[k]) for k, v in ocekavana.items())
    return type(ocekavana) is type(skutecna) and ocekavana == skutecna


def _zkontroluj_promennou(
    jmeno: str,
    ocekavana: object,
    promenne: dict[str, Promenna],
    prejmenovane: str | None,
    kontrolovana_jmena: set[str],
) -> str | None:
    if jmeno not in promenne:
        if jmeno == prejmenovane:
            # Hráč smí proměnnou přejmenovat (bonus). Stačí, když hodnotu drží jiné jméno.
            for jine_jmeno, promenna in promenne.items():
                if jine_jmeno not in kontrolovana_jmena and promenna.ma_hodnotu and _stejne(ocekavana, promenna.hodnota):
                    return None
            return f"Proměnná `{jmeno}` (nebo tvoje nové jméno pro ni) by měla obsahovat `{ocekavana!r}`."
        return (
            f"V programu chybí proměnná `{jmeno}`. Palubní počítač ji potřebuje – vytvoř ji: `{jmeno} = ...`"
        )
    promenna = promenne[jmeno]
    if promenna.ma_hodnotu and _stejne(ocekavana, promenna.hodnota):
        return None
    return (
        f"V proměnné `{jmeno}` je `{promenna.popis}` ({cesky_typ(promenna.typ)}), "
        f"ale palubní počítač čekal `{ocekavana!r}` ({cesky_typ(type(ocekavana).__name__)})."
    )


# ---------------------------------------------------------------- požadavky

_BINARNI = {
    "+": ast.Add,
    "-": ast.Sub,
    "*": ast.Mult,
    "/": ast.Div,
    "//": ast.FloorDiv,
    "%": ast.Mod,
    "**": ast.Pow,
}
_POROVNANI = {
    "==": ast.Eq,
    "!=": ast.NotEq,
    "<": ast.Lt,
    "<=": ast.LtE,
    ">": ast.Gt,
    ">=": ast.GtE,
}
_POPISY = {
    "print": "Použij `print()`",
    "input": "Zeptej se pomocí `input()`",
    "int": "Převeď text na celé číslo pomocí `int()`",
    "float": "Převeď text na desetinné číslo pomocí `float()`",
    "round": "Zaokrouhli pomocí `round()`",
    "komentar": "Napiš komentář `#`",
    "f-string": 'Použij f-string: `f"…{…}…"`',
    "if": "Použij podmínku `if`",
    "elif": "Použij `elif`",
    "else": "Použij `else`",
    "and": "Spoj podmínky pomocí `and`",
    "or": "Spoj podmínky pomocí `or`",
    "not": "Použij `not`",
    "match": "Použij `match`",
    "case": "Použij `case`",
    "//": "Použij celočíselné dělení `//`",
    "%": "Použij zbytek po dělení `%`",
    "lower": "Použij metodu `.lower()`",
    "upper": "Použij metodu `.upper()`",
    "replace": "Použij metodu `.replace()`",
}


def popis_pouzij(co: str) -> str:
    if co in _POPISY:
        return _POPISY[co]
    if co.endswith("=") and co[:-1] in _BINARNI:
        return f"Použij zkrácený zápis `{co}`"
    return f"Použij `{co}`"


class _Analyza:
    def __init__(self, kod: str):
        self.strom = ast.parse(kod)
        self.uzly = list(ast.walk(self.strom))
        self.slova: set[str] = set()
        self.komentaru = 0
        try:
            for token in tokenize.generate_tokens(io.StringIO(kod).readline):
                if token.type == tokenize.NAME:
                    self.slova.add(token.string)
                elif token.type == tokenize.COMMENT:
                    self.komentaru += 1
        except (tokenize.TokenError, SyntaxError):
            pass

    def pouziva(self, co: str) -> bool:
        if co == "komentar":
            return self.komentaru > 0
        if co == "f-string":
            return any(
                isinstance(u, ast.JoinedStr) and any(isinstance(h, ast.FormattedValue) for h in u.values)
                for u in self.uzly
            )
        if co in _BINARNI:
            return any(isinstance(u, (ast.BinOp, ast.AugAssign)) and isinstance(u.op, _BINARNI[co]) for u in self.uzly)
        if co.endswith("=") and co[:-1] in _BINARNI:
            return any(isinstance(u, ast.AugAssign) and isinstance(u.op, _BINARNI[co[:-1]]) for u in self.uzly)
        if co in _POROVNANI:
            return any(isinstance(u, ast.Compare) and any(isinstance(o, _POROVNANI[co]) for o in u.ops) for u in self.uzly)
        if keyword.iskeyword(co) or co in ("match", "case"):
            return co in self.slova
        jmeno = co.lstrip(".")
        return any(
            (isinstance(u, ast.Name) and u.id == jmeno) or (isinstance(u, ast.Attribute) and u.attr == jmeno)
            for u in self.uzly
        )


def _bez_komentaru(kod: str) -> str:
    try:
        casti = []
        for token in tokenize.generate_tokens(io.StringIO(kod).readline):
            if token.type != tokenize.COMMENT:
                casti.append(token.string)
        return " ".join(casti)
    except (tokenize.TokenError, SyntaxError):
        return re.sub(r"#.*", "", kod)


def _komentare(pocet: int) -> str:
    if pocet == 1:
        return "komentář"
    if 2 <= pocet <= 4:
        return "komentáře"
    return "komentářů"


def zkontroluj_pozadavky(kod: str, pozadavky: Pozadavky) -> list[VysledekPozadavku]:
    try:
        analyza: _Analyza | None = _Analyza(kod)
    except (SyntaxError, ValueError):
        analyza = None

    vysledky = []
    for co in pozadavky.pouzij:
        vysledky.append(VysledekPozadavku(bool(analyza and analyza.pouziva(co)), popis_pouzij(co)))
    for co in pozadavky.nepouzij:
        vysledky.append(VysledekPozadavku(bool(analyza and not analyza.pouziva(co)), f"Nepoužívej `{co}`"))
    bez_komentaru = _bez_komentaru(kod)
    for text in pozadavky.nesmi_obsahovat_text:
        vysledky.append(
            VysledekPozadavku(
                text not in bez_komentaru,
                f"Nepiš „{text}“ přímo do kódu – vezmi hodnotu z proměnné nebo ji spočítej",
            )
        )
    for text in pozadavky.musi_obsahovat_text:
        vysledky.append(VysledekPozadavku(text in kod, f"V kódu musí zůstat „{text}“"))
    if pozadavky.min_komentaru:
        pocet = pozadavky.min_komentaru
        vysledky.append(
            VysledekPozadavku(
                bool(analyza and analyza.komentaru >= pocet),
                f"Napiš aspoň {pocet} {_komentare(pocet)} `#`",
            )
        )
    return vysledky
