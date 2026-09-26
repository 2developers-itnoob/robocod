"""Hlídač pojmenování v úlohách.

Robocod slibuje, že ve vzorovém kódu nebudou matoucí jména jako
``for cislo in cisla``. Tenhle modul to kontroluje automaticky, takže
žádná nová úloha to pravidlo nemůže porušit.

Pravidla:
- žádná obecná jména (x, a, cislo, hodnota, vysledek, seznam…),
- jméno má aspoň 4 znaky,
- jen písmena bez diakritiky, číslice a podtržítko,
- žádná dvě jména, která se liší jen o jedno či dvě písmena.
"""

from __future__ import annotations

import ast
import itertools
import re

from robocod.engine.names import jmena_ze_stromu

ZAKAZANA_JMENA = frozenset(
    {
        "a", "b", "c", "d", "e", "f", "i", "j", "k", "l", "n", "m", "s", "t", "x", "y", "z",
        "cislo", "cisla", "hodnota", "hodnoty", "pole", "seznam", "promenna", "promenne",
        "data", "vysledek", "vysledky", "temp", "tmp", "vstup", "vystup", "text", "retezec",
        "prvek", "prvky", "item", "items", "value", "values", "foo", "bar", "baz", "obj",
        "vec", "veci", "neco", "number", "numbers", "string", "result",
    }
)
MIN_DELKA = 4
_RE_POVOLENE = re.compile(r"^[a-z_][a-z0-9_]*$|^[A-Z][A-Za-z0-9]*$")


def _vzdalenost(prvni: str, druhy: str) -> int:
    """Levenshteinova vzdálenost: kolik písmen je potřeba změnit."""
    predchozi = list(range(len(druhy) + 1))
    for i, znak_a in enumerate(prvni, 1):
        aktualni = [i]
        for j, znak_b in enumerate(druhy, 1):
            aktualni.append(min(predchozi[j] + 1, aktualni[j - 1] + 1, predchozi[j - 1] + (znak_a != znak_b)))
        predchozi = aktualni
    return predchozi[-1]


def zkontroluj_jmena(kod: str) -> list[str]:
    """Vrací seznam porušení pravidel (prázdný = v pořádku)."""
    try:
        strom = ast.parse(kod)
    except SyntaxError as e:
        return [f"kód nejde přeložit: {e}"]
    jmena = sorted(jmena_ze_stromu(strom).tvoje)

    problemy = []
    for jmeno in jmena:
        if jmeno in ZAKAZANA_JMENA:
            problemy.append(f"`{jmeno}` je příliš obecné jméno – napiš, co v proměnné opravdu je")
        elif len(jmeno) < MIN_DELKA:
            problemy.append(f"`{jmeno}` je moc krátké jméno (aspoň {MIN_DELKA} znaky)")
        if not _RE_POVOLENE.match(jmeno):
            problemy.append(f"`{jmeno}` smí obsahovat jen malá písmena bez diakritiky, číslice a _")
    for prvni, druhy in itertools.combinations(jmena, 2):
        if _vzdalenost(prvni, druhy) <= 2:
            problemy.append(f"`{prvni}` a `{druhy}` se liší jen o pár písmen – začátečník je splete")
    return problemy
