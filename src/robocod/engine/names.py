"""Rozpoznávání slov v kódu: co patří Pythonu a co si vymyslel hráč.

Tohle je srdce hry. Začátečník v kódu jako ``for cislo in cisla`` nepozná,
které slovo je příkaz Pythonu a které si jen někdo vymyslel. Každé slovo
proto dostane druh, podle kterého ho editor obarví a vysvětlí.
"""

from __future__ import annotations

import ast
import builtins
import keyword
import re
from dataclasses import dataclass, field

# Druhy slov (tokenů)
PYTHON = "python"  # klíčová slova a vestavěné funkce: if, for, print, input…
METODA = "metoda"  # funkce patřící k hodnotě: .upper(), .append()…
TVOJE = "tvoje"  # jména, která vymyslel hráč: zbyvajici_palivo…
NEZNAME = "nezname"  # jméno, které v programu nikde nevzniklo
TEXT = "text"
CISLO = "cislo"
KOMENTAR = "komentar"
OPERATOR = "operator"

KLICOVA_SLOVA = frozenset(keyword.kwlist)
MEKKA_KLICOVA_SLOVA = frozenset({"match", "case"})
VESTAVENE = frozenset(n for n in dir(builtins) if not n.startswith("_"))

_TROJITE_UVOZOVKY = (None, "'''", '"""')


@dataclass(frozen=True)
class Token:
    zacatek: int
    konec: int
    druh: str
    text: str


@dataclass(frozen=True)
class Stav:
    """Co zůstalo otevřené na konci řádku (víceřádkový text, závorky)."""

    uvozovky: str | None = None
    zavorky: int = 0

    def na_cislo(self) -> int:
        return _TROJITE_UVOZOVKY.index(self.uvozovky) + 3 * min(self.zavorky, 1000)

    @staticmethod
    def z_cisla(cislo: int) -> Stav:
        if cislo < 0:
            return Stav()
        return Stav(_TROJITE_UVOZOVKY[cislo % 3], cislo // 3)


@dataclass
class Jmena:
    """Jména, která v programu vznikla."""

    tvoje: set[str] = field(default_factory=set)
    moduly: set[str] = field(default_factory=set)
    atributy: set[str] = field(default_factory=set)


_RE_ZACATEK_TEXTU = re.compile(r"(?i:rb|br|fr|rf|[rbuf])?('''|\"\"\"|'|\")")
_RE_CISLO = re.compile(
    r"0[xXoObB][0-9a-fA-F_]+"
    r"|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?j?"
    r"|\.\d[\d_]*(?:[eE][+-]?\d+)?j?"
)
_RE_JMENO = re.compile(r"[^\W\d]\w*")
_RE_OPERATOR = re.compile(r"\*\*=?|//=?|->|:=|[-+*/%<>!=&|^@]=|.", re.DOTALL)


def rozloz_radek(
    radek: str,
    stav: Stav = Stav(),
    jmena: Jmena | None = None,
    nezname_jako_tvoje: bool = False,
) -> tuple[list[Token], Stav]:
    """Rozloží jeden řádek kódu na obarvitelné kousky.

    ``nezname_jako_tvoje`` se hodí pro ukázky v textu zadání, kde se jméno
    může objevit bez toho, aby bylo vidět, kde vzniklo.
    """
    jmena = jmena or Jmena()
    tokeny: list[Token] = []
    i = 0
    n = len(radek)
    zavorky = stav.zavorky

    if stav.uvozovky:
        konec = radek.find(stav.uvozovky)
        if konec == -1:
            return ([Token(0, n, TEXT, radek)] if n else []), stav
        konec += 3
        tokeny.append(Token(0, konec, TEXT, radek[:konec]))
        i = konec

    while i < n:
        znak = radek[i]
        if znak.isspace():
            i += 1
            continue

        if znak == "#":
            tokeny.append(Token(i, n, KOMENTAR, radek[i:]))
            break

        shoda = _RE_ZACATEK_TEXTU.match(radek, i)
        if shoda:
            predpona = radek[i : shoda.start(1)].lower()
            uvozovky = shoda.group(1)
            if len(uvozovky) == 3:
                konec = radek.find(uvozovky, shoda.end())
                if konec == -1:
                    tokeny.append(Token(i, n, TEXT, radek[i:]))
                    return tokeny, Stav(uvozovky, zavorky)
                konec += 3
                tokeny.append(Token(i, konec, TEXT, radek[i:konec]))
            else:
                konec, uzavreny = _konec_textu(radek, shoda.end(), uvozovky)
                if "f" in predpona:
                    tokeny.extend(
                        _rozloz_fstring(radek, i, shoda.end(), konec, uzavreny, jmena, nezname_jako_tvoje)
                    )
                else:
                    tokeny.append(Token(i, konec, TEXT, radek[i:konec]))
            i = konec
            continue

        if znak.isdigit() or (znak == "." and i + 1 < n and radek[i + 1].isdigit()):
            shoda = _RE_CISLO.match(radek, i)
            konec = shoda.end() if shoda else i + 1
            tokeny.append(Token(i, konec, CISLO, radek[i:konec]))
            i = konec
            continue

        shoda = _RE_JMENO.match(radek, i)
        if shoda:
            slovo = shoda.group()
            predchozi = tokeny[-1] if tokeny else None
            druh = _druh_jmena(
                slovo, radek, shoda.end(), predchozi, not tokeny, zavorky, jmena, nezname_jako_tvoje
            )
            tokeny.append(Token(i, shoda.end(), druh, slovo))
            i = shoda.end()
            continue

        shoda = _RE_OPERATOR.match(radek, i)
        operator = shoda.group()
        if operator in "([{":
            zavorky += 1
        elif operator in ")]}":
            zavorky = max(0, zavorky - 1)
        tokeny.append(Token(i, shoda.end(), OPERATOR, operator))
        i = shoda.end()

    return tokeny, Stav(None, zavorky)


def _konec_textu(radek: str, od: int, uvozovka: str) -> tuple[int, bool]:
    """Najde konec jednořádkového textu. Vrací (index za ním, jestli byl uzavřený)."""
    i = od
    while i < len(radek):
        if radek[i] == "\\":
            i += 2
            continue
        if radek[i] == uvozovka:
            return i + 1, True
        i += 1
    return len(radek), False


def _rozloz_fstring(
    radek: str,
    zacatek: int,
    telo_od: int,
    konec: int,
    uzavreny: bool,
    jmena: Jmena,
    nezname_jako_tvoje: bool,
) -> list[Token]:
    """Text f-stringu je text, ale výrazy ve {} se barví jako kód."""
    telo_do = konec - 1 if uzavreny else konec
    tokeny: list[Token] = []
    usek_od = zacatek
    j = telo_od
    while j < telo_do:
        if radek[j] != "{":
            j += 1
            continue
        if j + 1 < telo_do and radek[j + 1] == "{":
            j += 2
            continue

        tokeny.append(Token(usek_od, j + 1, TEXT, radek[usek_od : j + 1]))
        hloubka = 0
        k = j + 1
        vyraz_do = None
        while k < telo_do:
            znak = radek[k]
            if znak in "([{":
                hloubka += 1
            elif znak in ")]}":
                if hloubka == 0:
                    break
                hloubka -= 1
            elif znak in "'\"":
                dalsi = radek.find(znak, k + 1)
                if dalsi == -1 or dalsi >= telo_do:
                    k = telo_do
                    break
                k = dalsi
            elif hloubka == 0 and vyraz_do is None and znak in ":!":
                if not (znak == "!" and k + 1 < telo_do and radek[k + 1] == "="):
                    vyraz_do = k
            k += 1
        if vyraz_do is None:
            vyraz_do = k

        vnitrni, _ = rozloz_radek(radek[j + 1 : vyraz_do], Stav(), jmena, nezname_jako_tvoje)
        posun = j + 1
        tokeny.extend(Token(t.zacatek + posun, t.konec + posun, t.druh, t.text) for t in vnitrni)
        usek_od = vyraz_do
        j = k + 1

    tokeny.append(Token(usek_od, konec, TEXT, radek[usek_od:konec]))
    return [t for t in tokeny if t.konec > t.zacatek]


def _druh_jmena(
    slovo: str,
    radek: str,
    konec: int,
    predchozi: Token | None,
    prvni_na_radku: bool,
    zavorky: int,
    jmena: Jmena,
    nezname_jako_tvoje: bool,
) -> str:
    if predchozi is not None and predchozi.text == ".":
        return TVOJE if slovo in jmena.atributy else METODA
    if slovo in KLICOVA_SLOVA:
        return PYTHON
    zbytek = radek[konec:].lstrip()
    if (
        slovo in MEKKA_KLICOVA_SLOVA
        and prvni_na_radku
        and zbytek
        and not zbytek.startswith(("=", ".", ",", ")", ":"))
    ):
        return PYTHON
    if slovo == "_" and predchozi is not None and predchozi.text == "case":
        return PYTHON
    if zavorky > 0 and zbytek.startswith("=") and not zbytek.startswith("=="):
        # pojmenovaný parametr, třeba print(..., end="")
        return TVOJE if slovo in jmena.tvoje else PYTHON
    if slovo in jmena.moduly:
        return PYTHON
    if slovo in jmena.tvoje:
        return TVOJE
    if slovo in VESTAVENE:
        return PYTHON
    return TVOJE if nezname_jako_tvoje else NEZNAME


def rozloz_kod(kod: str, jmena: Jmena | None = None, nezname_jako_tvoje: bool = False) -> list[list[Token]]:
    """Rozloží celý kód, vrací tokeny po řádcích."""
    stav = Stav()
    radky = []
    for radek in kod.split("\n"):
        tokeny, stav = rozloz_radek(radek, stav, jmena, nezname_jako_tvoje)
        radky.append(tokeny)
    return radky


def definovana_jmena(kod: str) -> Jmena:
    """Zjistí, která jména v kódu vznikla (proměnné, funkce, parametry…).

    Když kód zrovna nejde přeložit (hráč ještě píše), jména se odhadnou.
    """
    try:
        strom = ast.parse(kod)
    except (SyntaxError, ValueError):
        return _jmena_odhadem(kod)
    return jmena_ze_stromu(strom)


def jmena_ze_stromu(strom: ast.AST) -> Jmena:
    jmena = Jmena()
    for uzel in ast.walk(strom):
        if isinstance(uzel, ast.Name) and isinstance(uzel.ctx, (ast.Store, ast.Del)):
            jmena.tvoje.add(uzel.id)
        elif isinstance(uzel, ast.arg):
            jmena.tvoje.add(uzel.arg)
        elif isinstance(uzel, (ast.FunctionDef, ast.AsyncFunctionDef)):
            jmena.tvoje.add(uzel.name)
        elif isinstance(uzel, ast.ClassDef):
            jmena.tvoje.add(uzel.name)
            for prvek in uzel.body:
                if isinstance(prvek, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    jmena.atributy.add(prvek.name)
        elif isinstance(uzel, (ast.Import, ast.ImportFrom)):
            for alias in uzel.names:
                jmena.moduly.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(uzel, ast.ExceptHandler) and uzel.name:
            jmena.tvoje.add(uzel.name)
        elif isinstance(uzel, (ast.MatchAs, ast.MatchStar)) and uzel.name:
            jmena.tvoje.add(uzel.name)
        elif isinstance(uzel, ast.MatchMapping) and uzel.rest:
            jmena.tvoje.add(uzel.rest)
        elif isinstance(uzel, ast.Attribute) and isinstance(uzel.ctx, ast.Store):
            jmena.atributy.add(uzel.attr)
        elif isinstance(uzel, (ast.Global, ast.Nonlocal)):
            jmena.tvoje.update(uzel.names)
    return jmena


_RE_PRIRAZENI = re.compile(
    r"^\s*([^\W\d]\w*(?:\s*,\s*[^\W\d]\w*)*)\s*(?:\*\*|//|[-+*/%@&|^])?=(?!=)"
)
_RE_FOR = re.compile(r"\bfor\s+([^\W\d]\w*(?:\s*,\s*[^\W\d]\w*)*)\s+in\b")
_RE_DEF = re.compile(r"\b(?:def|class)\s+([^\W\d]\w*)\s*(?:\(([^)]*))?")
_RE_IMPORT = re.compile(r"^\s*(?:from\s+\S+\s+)?import\s+(.+)")


def _jmena_odhadem(kod: str) -> Jmena:
    jmena = Jmena()
    for radek in _bez_textu_a_komentaru(kod).split("\n"):
        if shoda := _RE_PRIRAZENI.match(radek):
            jmena.tvoje.update(j.strip() for j in shoda.group(1).split(","))
        for shoda in _RE_FOR.finditer(radek):
            jmena.tvoje.update(j.strip() for j in shoda.group(1).split(","))
        for shoda in _RE_DEF.finditer(radek):
            jmena.tvoje.add(shoda.group(1))
            for parametr in (shoda.group(2) or "").split(","):
                parametr = parametr.split("=")[0].split(":")[0].strip(" *")
                if parametr.isidentifier():
                    jmena.tvoje.add(parametr)
        if shoda := _RE_IMPORT.match(radek):
            for cast in shoda.group(1).split(","):
                slova = cast.split()
                if slova:
                    jmena.moduly.add(slova[-1].split(".")[0])
    return jmena


def _bez_textu_a_komentaru(kod: str) -> str:
    """Nahradí texty a komentáře mezerami, aby je odhad jmen nečetl."""
    radky = []
    for radek, tokeny in zip(kod.split("\n"), rozloz_kod(kod, Jmena(), nezname_jako_tvoje=True)):
        znaky = list(radek)
        for token in tokeny:
            if token.druh in (TEXT, KOMENTAR):
                znaky[token.zacatek : token.konec] = " " * (token.konec - token.zacatek)
        radky.append("".join(znaky))
    return "\n".join(radky)
