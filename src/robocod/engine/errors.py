"""Překlad chyb Pythonu do lidské češtiny.

Traceback je pro začátečníka nečitelný. Tady z něj vznikne nadpis,
vysvětlení, co se stalo, a tip, jak to spravit. Původní anglická hláška
zůstává vidět menším písmem, aby se hráč postupně naučil číst i ji.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from robocod.engine.names import KLICOVA_SLOVA, VESTAVENE, definovana_jmena
from robocod.engine.runner import ChybaBehu

TYPY_CESKY = {
    "int": "celé číslo",
    "float": "desetinné číslo",
    "str": "text",
    "bool": "pravda/nepravda",
    "list": "seznam",
    "tuple": "n-tice",
    "dict": "slovník",
    "set": "množina",
    "NoneType": "nic (None)",
    "function": "funkce",
    "type": "třída",
}


def cesky_typ(typ: str) -> str:
    return TYPY_CESKY.get(typ, typ)


@dataclass
class PratelskaChyba:
    nadpis: str
    vysvetleni: str
    radek: int | None = None
    puvodni: str = ""


def preloz_chybu(chyba: ChybaBehu, kod: str = "", vstupy: list[str] | None = None) -> PratelskaChyba:
    prekladac = _PREKLADACE.get(chyba.typ)
    if chyba.typ in ("SyntaxError", "IndentationError", "TabError"):
        prekladac = _syntax
    nadpis, vysvetleni = prekladac(chyba, kod, vstupy or []) if prekladac else _obecna(chyba)

    radek = chyba.radek
    if radek and kod:
        radky = kod.split("\n")
        if 0 < radek <= len(radky) and radky[radek - 1].strip():
            vysvetleni += f"\n\nŘádek {radek}: `{radky[radek - 1].strip()}`"

    if chyba.typ in _VLASTNI_TYPY:
        puvodni = ""
    elif chyba.zprava:
        puvodni = f"{chyba.typ}: {chyba.zprava}"
    else:
        puvodni = chyba.typ
    return PratelskaChyba(nadpis, vysvetleni, radek, puvodni)


def _obecna(chyba: ChybaBehu) -> tuple[str, str]:
    return (
        "Program spadl na chybě",
        f"Python ohlásil chybu `{chyba.typ}`. Přečti si původní hlášku níže – "
        "často napoví, co je špatně.",
    )


# ---------------------------------------------------------------- syntax


_SYNTAX = [
    (
        r"expected ':'",
        "Chybí dvojtečka",
        "Za `if`, `elif`, `else`, `for`, `while`, `def`, `match` a `case` musí být "
        "na konci řádku dvojtečka `:`.",
    ),
    (
        r"unterminated (triple-quoted )?string literal",
        "Neukončený text",
        "Text začíná uvozovkou, ale chybí mu uvozovka na konci. Každý text musí být "
        'v uvozovkách z obou stran: `"takhle"`.',
    ),
    (
        r"'[(\[{]' was never closed",
        "Neuzavřená závorka",
        "Někde je otevřená závorka, ke které chybí zavírací. Každá `(` potřebuje svou `)`.",
    ),
    (
        r"unmatched '[)\]}]'",
        "Zavírací závorka navíc",
        "Na řádku je zavírací závorka, ke které nepatří žádná otevírací.",
    ),
    (
        r"closing parenthesis .* does not match",
        "Závorky k sobě nesedí",
        "Zavírací závorka je jiného druhu než otevírací. `(` se zavírá `)`, `[` se zavírá `]`.",
    ),
    (
        r"Perhaps you forgot a comma",
        "Chybí čárka?",
        "Když dáváš do `print()` víc věcí, odděl je čárkou: `print(\"Palivo:\", zbyvajici_palivo)`.",
    ),
    (
        r"Maybe you meant '==' |instead of '='",
        "Jedno = místo dvou ==",
        "Jedno `=` **ukládá** hodnotu do proměnné. Pro **porovnání** v podmínce patří dvě: `==`.",
    ),
    (
        r"cannot assign to literal",
        "Obrácené přiřazení",
        "Na levé straně `=` musí být jméno, do kterého se ukládá: `palivo = 5`, ne `5 = palivo`.",
    ),
    (
        r"cannot assign to function call",
        "Do volání funkce nejde ukládat",
        "Na levé straně `=` musí být jméno proměnné, ne volání funkce jako `input()` nebo `print()`.",
    ),
    (
        r"invalid character '[“”„‟]'",
        "Typografické uvozovky",
        "V kódu jsou „české“ uvozovky. Python rozumí jen rovným uvozovkám `\"` nebo `'`.",
    ),
    (
        r"invalid character",
        "Neplatný znak",
        "Na řádku je znak, kterému Python nerozumí. Nevkopíroval se odněkud zvláštní znak?",
    ),
    (
        r"invalid decimal literal",
        "Číslo spojené s písmeny",
        "Jméno nesmí začínat číslicí (`3kontejnery` nejde, `kontejnery3` ano). "
        "Desetinná čísla se píšou s tečkou: `7.5`.",
    ),
    (
        r"Missing parentheses in call to 'print'",
        "Chybí závorky u print",
        "Za `print` patří závorky: `print(\"Ahoj\")`.",
    ),
    (
        r"expected an indented block",
        "Chybí odsazení",
        "Řádky pod příkazem, který končí dvojtečkou (`if`, `else`, `for`…), musí být "
        "odsazené o 4 mezery. Stiskni na začátku řádku Tab.",
    ),
    (
        r"unexpected indent",
        "Odsazení navíc",
        "Tenhle řádek je odsazený, ale nemá být. Odsazují se jen řádky pod příkazem s dvojtečkou.",
    ),
    (
        r"unindent does not match|inconsistent use of tabs",
        "Odsazení nesedí",
        "Řádky, které patří k sobě, musí mít stejný počet mezer na začátku.",
    ),
    (
        r"f-string: expecting '}'",
        "Neuzavřená složená závorka",
        "Ve f-stringu chybí zavírací `}`. Každé `{` potřebuje svoje `}`.",
    ),
    (
        r"expected 'else' after 'if' expression",
        "Nedokončená podmínka",
        "Tady Python čekal celou podmínku. Nechybí dvojtečka nebo odsazení?",
    ),
]


def _syntax(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    zprava = chyba.zprava or ""
    for vzor, nadpis, vysvetleni in _SYNTAX:
        if re.search(vzor, zprava):
            return nadpis, vysvetleni
    if shoda := re.search(r"Did you mean '(\w+)'", zprava):
        return "Překlep?", f"Tomuhle slovu Python nerozumí. Nemyslíš `{shoda.group(1)}`?"
    return (
        "Python tomuhle řádku nerozumí",
        "Zápis nedává Pythonu smysl. Zkontroluj uvozovky, závorky, dvojtečky a čárky – "
        "chyba bývá na označeném řádku nebo na řádku nad ním.",
    )


# ---------------------------------------------------------------- běh


def _name_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    jmeno = chyba.jmeno
    if not jmeno and (shoda := re.search(r"name '(\w+)'", chyba.zprava)):
        jmeno = shoda.group(1)
    jmeno = jmeno or "?"
    vysvetleni = (
        f"Python jméno `{jmeno}` nezná. Jméno vznikne až ve chvíli, kdy do něj něco uložíš "
        f"(`{jmeno} = ...`). Pozor na překlepy – `Palivo` a `palivo` jsou pro Python dvě různá jména."
    )
    kandidati = (definovana_jmena(kod).tvoje | VESTAVENE | KLICOVA_SLOVA) - {jmeno}
    podobne = difflib.get_close_matches(jmeno, kandidati, n=1, cutoff=0.75)
    if not podobne:
        podobne = [k for k in kandidati if k.lower() == jmeno.lower()][:1]
    if podobne:
        vysvetleni += f"\n\nNemyslíš `{podobne[0]}`?"
    else:
        vysvetleni += f'\n\nJestli je to text, patří do uvozovek: `"{jmeno}"`.'
    return f"Neznámé jméno {jmeno}", vysvetleni


def _type_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    zprava = chyba.zprava
    if "can only concatenate str" in zprava:
        return (
            "Text a číslo nejde spojit pomocí +",
            "Spojuješ text s číslem pomocí `+`. Buď použij f-string "
            '(`f"Palivo: {zbyvajici_palivo}"`), nebo čárku v `print()`, nebo číslo převeď na text `str(...)`.',
        )
    if shoda := re.search(r"unsupported operand type\(s\) for (\S+): '(\w+)' and '(\w+)'", zprava):
        operator, levy, pravy = shoda.groups()
        if "str" in (levy, pravy):
            return (
                "Počítáš s textem",
                f"Operace `{operator}` nejde mezi hodnotami typu „{cesky_typ(levy)}“ a „{cesky_typ(pravy)}“. "
                "Jedna z hodnot je text – typicky odpověď z `input()`, "
                "která je **vždycky text**. Převeď ji na číslo: `int(...)` nebo `float(...)`.",
            )
        return "Tyhle hodnoty spolu nejde spočítat", f"Operace `{operator}` nejde s těmito typy hodnot."
    if "can't multiply sequence by non-int" in zprava:
        return (
            "Text krát desetinné číslo",
            "Text jde násobit jen celým číslem (`\"ha\" * 3` je `\"hahaha\"`). "
            "Nejspíš počítáš s odpovědí z `input()` – převeď ji na číslo.",
        )
    if shoda := re.search(r"'(<|>|<=|>=)' not supported between instances of '(\w+)' and '(\w+)'", zprava):
        return (
            "Porovnáváš text s číslem",
            "Text a číslo nejde porovnat, kdo je větší. Nejspíš porovnáváš odpověď z `input()` – "
            "převeď ji nejdřív na číslo pomocí `int()`.",
        )
    if shoda := re.search(r"'(\w+)' object is not callable", zprava):
        return (
            "Tohle není funkce",
            f"Za hodnotou typu „{cesky_typ(shoda.group(1))}“ jsou závorky `()`, jako by to byla funkce. "
            "Nejmenuje se nějaká proměnná stejně jako funkce Pythonu (třeba `input = ...`)?",
        )
    return "Špatný typ hodnoty", "Hodnota je jiného typu, než Python na tomhle místě potřebuje."


def _value_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    zprava = chyba.zprava
    if shoda := re.search(r"invalid literal for int\(\) with base 10: '(.*)'", zprava):
        hodnota = shoda.group(1)
        if hodnota == "":
            return "Prázdná odpověď", "`int()` dostal prázdný text. Odpověď na otázku chybí."
        if "," in hodnota or "." in hodnota:
            return (
                "Desetinné číslo v int()",
                f"`int()` umí jen celá čísla, ale dostal `{hodnota}`. Pro desetinná čísla použij "
                "`float()` a desetinnou tečku.",
            )
        return "Tohle není číslo", f"`int()` dostal text `{hodnota}`, a to není celé číslo."
    if shoda := re.search(r"could not convert string to float: '(.*)'", zprava):
        hodnota = shoda.group(1)
        if "," in hodnota:
            return (
                "Desetinná čárka",
                f"Python píše desetinnou **tečku**, ne čárku: `{hodnota.replace(',', '.')}`, ne `{hodnota}`.",
            )
        return "Tohle není číslo", f"`float()` dostal text `{hodnota}`, a to není číslo."
    return "Špatná hodnota", "Funkce dostala hodnotu, se kterou neumí pracovat."


def _zero_division(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return (
        "Dělení nulou",
        "Nulou dělit nejde ani v Pythonu. Zkontroluj, jestli číslo, kterým dělíš, nemůže být 0.",
    )


def _attribute_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    if shoda := re.search(r"'(\w+)' object has no attribute '(\w+)'", chyba.zprava):
        typ, metoda = shoda.groups()
        return (
            f"Hodnota nemá .{metoda}",
            f"Hodnota typu {cesky_typ(typ)} nemá `.{metoda}`. Zkontroluj překlep a jestli "
            "pracuješ se správnou hodnotou.",
        )
    return "Neznámá metoda", "Hodnota nemá metodu nebo vlastnost, kterou voláš."


def _index_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return (
        "Mimo rozsah",
        "Sahá se na pozici, která neexistuje. Pozor: pozice se počítají od 0, takže poslední "
        "prvek seznamu o 3 prvcích je na pozici 2.",
    )


def _key_error(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return "Neznámý klíč", f"Ve slovníku není klíč {chyba.zprava}."


def _recursion(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return "Funkce volá sama sebe donekonečna", "Funkce se volala pořád dokola, až Python přestal."


def _doslo_vstupu(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    if vstupy:
        pocet = len(vstupy)
        return (
            "Program chce další odpověď",
            f"Program zavolal `input()` víckrát, než palubní počítač čekal – má pro něj jen "
            f"{pocet} {_odpovedi(pocet)}. Nemáš v kódu `input()` navíc?\n\n"
            "Když program spouštíš sám, přidej další odpověď do políčka **Odpovědi** (oddělené středníkem).",
        )
    return (
        "Program chce odpověď",
        "Program se ptá pomocí `input()`, ale nemá odpověď. Napiš ji do políčka **Odpovědi** "
        "pod editorem (víc odpovědí odděl středníkem).",
    )


def _odpovedi(pocet: int) -> str:
    if pocet == 1:
        return "odpověď"
    if 2 <= pocet <= 4:
        return "odpovědi"
    return "odpovědí"


def _casovy_limit(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return (
        "Program běží moc dlouho",
        f"Program neskončil do {chyba.zprava or '3'} s, tak ho Robocod zastavil. Nejspíš se "
        "zacyklil – běží v cyklu, který nikdy neskončí.",
    )


def _prilis_vystupu(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return (
        "Příliš mnoho výpisu",
        "Program vypsal tolik textu, že ho Robocod zastavil. Nejspíš vypisuje v cyklu, "
        "který nikdy neskončí.",
    )


def _chybi_promenna(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    jmeno = chyba.jmeno
    return (
        f"Chybí proměnná {jmeno}",
        f"Palubní počítač chtěl pro test nastavit proměnnou `{jmeno}`, ale v kódu ji nenašel. "
        f"Nech ji na začátku programu (`{jmeno} = ...`) a nepřejmenovávej ji.",
    )


def _pad_interpretu(chyba: ChybaBehu, kod: str, vstupy: list[str]) -> tuple[str, str]:
    return (
        "Program se nepodařilo spustit",
        "Python spadl ještě předtím, než mohl ohlásit chybu. Zkus program zjednodušit.",
    )


_VLASTNI_TYPY = {"DosloVstupu", "CasovyLimit", "PrilisMocVystupu", "ChybiPromenna", "PadInterpretu"}

_PREKLADACE = {
    "NameError": _name_error,
    "UnboundLocalError": _name_error,
    "TypeError": _type_error,
    "ValueError": _value_error,
    "ZeroDivisionError": _zero_division,
    "AttributeError": _attribute_error,
    "IndexError": _index_error,
    "KeyError": _key_error,
    "RecursionError": _recursion,
    "DosloVstupu": _doslo_vstupu,
    "CasovyLimit": _casovy_limit,
    "PrilisMocVystupu": _prilis_vystupu,
    "ChybiPromenna": _chybi_promenna,
    "PadInterpretu": _pad_interpretu,
}
