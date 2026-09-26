"""Převod jednoduchého markdownu z úloh na HTML pro Qt.

Podporuje odstavce, **tučné**, *kurzívu*, `kód`, bloky ``` a odrážky.
Kód v textu se barví stejně jako v editoru, aby hráč všude viděl
stejné barvy pro slova Pythonu a pro svoje jména.
"""

from __future__ import annotations

import html
import re

from robocod.engine import names
from robocod.ui import theme


def kod_na_html(kod: str, jmena: names.Jmena | None = None) -> str:
    """Obarví kód. Jména, která v něm nevznikla, bere jako jména hráče."""
    jmena = jmena or names.definovana_jmena(kod)
    radky = []
    for radek, tokeny in zip(kod.split("\n"), names.rozloz_kod(kod, jmena, nezname_jako_tvoje=True)):
        casti = []
        pozice = 0
        for token in tokeny:
            casti.append(html.escape(radek[pozice : token.zacatek]))
            casti.append(_obarvi(token.druh, html.escape(token.text)))
            pozice = token.konec
        casti.append(html.escape(radek[pozice:]))
        radky.append("".join(casti))
    return "\n".join(radky)


def _obarvi(druh: str, text: str) -> str:
    barva = theme.BARVY_KODU.get(druh, theme.TEXT)
    styl = f"color:{barva};"
    if druh == names.TVOJE:
        styl += "font-weight:600;"
    elif druh in (names.KOMENTAR, names.METODA):
        styl += "font-style:italic;"
    elif druh == names.NEZNAME:
        styl += "text-decoration:underline;"
    return f'<span style="{styl}">{text}</span>'


def _inline(text: str, jmena: names.Jmena | None) -> str:
    casti = re.split(r"(`[^`]+`)", text)
    vysledek = []
    rodina = theme.rodina_pisma_kodu()
    for cast in casti:
        if len(cast) > 2 and cast.startswith("`") and cast.endswith("`"):
            kod = cast[1:-1]
            obarveny = kod_na_html(kod, _jmena_pro_ukazku(kod, jmena))
            vysledek.append(
                f'<span style="font-family:\'{rodina}\'; background-color:{theme.POZADI_KODU};">'
                f"&nbsp;{obarveny}&nbsp;</span>"
            )
        else:
            kus = html.escape(cast)
            kus = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", kus)
            kus = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", kus)
            vysledek.append(kus)
    return "".join(vysledek)


def _jmena_pro_ukazku(kod: str, jmena: names.Jmena | None) -> names.Jmena:
    vlastni = names.definovana_jmena(kod)
    if jmena:
        vlastni.tvoje |= jmena.tvoje
        vlastni.moduly |= jmena.moduly
    return vlastni


def _blok(obsah_html: str, barva_okraje: str) -> str:
    rodina = theme.rodina_pisma_kodu()
    return (
        f'<table width="100%" cellpadding="9" style="background-color:{theme.POZADI_KODU}; '
        f'margin: 4px 0 10px 0; border-left: 3px solid {barva_okraje};"><tr><td>'
        f'<p style="font-family:\'{rodina}\'; white-space:pre-wrap; margin:0;">{obsah_html}</p>'
        "</td></tr></table>"
    )


def blok_kodu_html(kod: str, jmena: names.Jmena | None = None) -> str:
    return _blok(kod_na_html(kod, _jmena_pro_ukazku(kod, jmena)), theme.OKRAJ)


def blok_vystupu_html(vystup: str) -> str:
    """Ukázka výpisu programu – není to kód, proto se nebarví."""
    return _blok(f'<span style="color:{theme.TEXT};">{html.escape(vystup)}</span>', theme.ZELENA)


def md_na_html(text: str, jmena: names.Jmena | None = None) -> str:
    """Bloky ```vystup jsou ukázky výpisu, ostatní bloky ``` jsou kód."""
    vysledek = []
    casti = re.split(r"```([a-z]*)\n?(.*?)\n?```", text, flags=re.DOTALL)
    for index in range(0, len(casti), 3):
        vysledek.append(_odstavce(casti[index], jmena))
        if index + 2 < len(casti):
            jazyk, blok = casti[index + 1], casti[index + 2]
            vysledek.append(blok_vystupu_html(blok) if jazyk == "vystup" else blok_kodu_html(blok, jmena))
    return "".join(vysledek)


def radek_na_html(text: str, jmena: names.Jmena | None = None) -> str:
    """Jeden řádek markdownu bez obalového odstavce."""
    return _inline(text, jmena)


def _odstavce(text: str, jmena: names.Jmena | None) -> str:
    vysledek = []
    for odstavec in re.split(r"\n\s*\n", text.strip()):
        if not odstavec.strip():
            continue
        radky = odstavec.split("\n")
        for znacka, vzor in (("ul", _RE_ODRAZKA), ("ol", _RE_CISLOVANI)):
            if all(vzor.match(r) for r in radky):
                polozky = "".join("<li>" + _inline(vzor.sub("", r), jmena) + "</li>" for r in radky)
                vysledek.append(f'<{znacka} style="margin: 0 0 8px 0;">{polozky}</{znacka}>')
                break
        else:
            obsah = "<br>".join(_inline(r, jmena) for r in radky)
            vysledek.append(f'<p style="margin: 0 0 8px 0;">{obsah}</p>')
    return "".join(vysledek)


_RE_ODRAZKA = re.compile(r"^\s*[-•]\s")
_RE_CISLOVANI = re.compile(r"^\s*\d+\.\s")
