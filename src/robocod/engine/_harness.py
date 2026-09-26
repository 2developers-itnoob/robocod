"""Spouští kód hráče v odděleném procesu.

Používá jen standardní knihovnu: spouští se přes ``python -I`` a nesmí
importovat nic z Robocodu. Zadání dostane v JSON souboru a výsledek
(výpis, proměnné, chybu) zapíše do jiného JSON souboru.
"""

import ast
import builtins
import io
import json
import sys
import types

NAZEV_SOUBORU = "<tvuj_kod>"
MAX_VYSTUP = 20_000
MAX_DELKA_POPISU = 300


class PrilisMocVystupu(BaseException):
    """Program vypsal víc, než se vejde na obrazovku (nejspíš nekonečný cyklus)."""


class DosloVstupu(BaseException):
    """Program chtěl další odpověď od input(), ale žádná už není."""


class _Zachytavac(io.TextIOBase):
    def __init__(self):
        self.casti = []
        self.delka = 0

    def writable(self):
        return True

    def write(self, text):
        if not isinstance(text, str):
            raise TypeError(f"write() argument must be str, not {type(text).__name__}")
        self.delka += len(text)
        if self.delka > MAX_VYSTUP:
            raise PrilisMocVystupu()
        self.casti.append(text)
        return len(text)

    def text(self):
        return "".join(self.casti)


class _Nepodporovano(Exception):
    pass


def _na_json(hodnota, hloubka=0):
    if hodnota is None or isinstance(hodnota, (bool, str, float)):
        if isinstance(hodnota, str) and len(hodnota) > 10_000:
            raise _Nepodporovano()
        return hodnota
    if isinstance(hodnota, int):
        if hodnota.bit_length() > 1000:
            raise _Nepodporovano()
        return hodnota
    if hloubka < 4 and isinstance(hodnota, (list, tuple)) and len(hodnota) <= 1000:
        return [_na_json(prvek, hloubka + 1) for prvek in hodnota]
    if hloubka < 4 and isinstance(hodnota, dict) and len(hodnota) <= 1000:
        if all(isinstance(klic, str) for klic in hodnota):
            return {klic: _na_json(prvek, hloubka + 1) for klic, prvek in hodnota.items()}
    raise _Nepodporovano()


def _popis(hodnota):
    try:
        text = repr(hodnota)
    except BaseException:
        text = f"<{type(hodnota).__name__}>"
    if len(text) > MAX_DELKA_POPISU:
        text = text[: MAX_DELKA_POPISU - 1] + "…"
    return text


def _promenne(prostredi):
    vysledek = {}
    for jmeno, hodnota in list(prostredi.items()):
        if jmeno.startswith("__") or isinstance(hodnota, types.ModuleType):
            continue
        zaznam = {"typ": type(hodnota).__name__, "popis": _popis(hodnota), "ma_hodnotu": False}
        if isinstance(hodnota, (types.FunctionType, type)):
            zaznam["popis"] = f"<{'funkce' if isinstance(hodnota, types.FunctionType) else 'třída'} {jmeno}>"
        else:
            try:
                zaznam["hodnota"] = _na_json(hodnota)
                zaznam["ma_hodnotu"] = True
            except (_Nepodporovano, RecursionError):
                pass
        vysledek[jmeno] = zaznam
    return vysledek


def _nastav_hodnoty(strom, nastav):
    """Pro test přepíše počáteční hodnoty proměnných, např. palivo_v_nadrzi = 1000.

    Mění se jen první přiřazení na nejvyšší úrovni, čísla řádků zůstanou stejná.
    Vrací jména, která se v kódu nenašla.
    """
    zbyva = dict(nastav)
    for uzel in strom.body:
        if not zbyva:
            break
        if isinstance(uzel, ast.Assign) and len(uzel.targets) == 1:
            cil = uzel.targets[0]
        elif isinstance(uzel, ast.AnnAssign) and uzel.value is not None:
            cil = uzel.target
        else:
            continue
        if isinstance(cil, ast.Name) and cil.id in zbyva:
            nova = ast.parse(repr(zbyva.pop(cil.id)), mode="eval").body
            for potomek in ast.walk(nova):
                ast.copy_location(potomek, uzel.value)
            uzel.value = nova
    return list(zbyva)


def _radek_chyby(chyba):
    radek = None
    ramec = chyba.__traceback__
    while ramec is not None:
        if ramec.tb_frame.f_code.co_filename == NAZEV_SOUBORU:
            radek = ramec.tb_lineno
        ramec = ramec.tb_next
    return radek


def _omez_pamet():
    if sys.platform.startswith("linux"):
        try:
            import resource

            limit = 1 << 30
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        except (ImportError, ValueError, OSError):
            pass


def spust(kod, vstupy, nastav):
    vystup = _Zachytavac()
    fronta = list(vstupy)

    def input_z_testu(vyzva=""):
        vystup.write(str(vyzva))
        if not fronta:
            raise DosloVstupu()
        odpoved = fronta.pop(0)
        vystup.write(odpoved + "\n")
        return odpoved

    prostredi = {"__name__": "__main__", "__builtins__": builtins}
    chyba = None
    puvodni_input = builtins.input
    builtins.input = input_z_testu
    sys.stdout = sys.stderr = vystup
    sys.stdin = io.StringIO("")
    try:
        strom = ast.parse(kod, NAZEV_SOUBORU)
        chybejici = _nastav_hodnoty(strom, nastav) if nastav else []
        if chybejici:
            chyba = {"typ": "ChybiPromenna", "zprava": "", "jmeno": chybejici[0]}
        else:
            exec(compile(strom, NAZEV_SOUBORU, "exec"), prostredi)
    except SyntaxError as e:
        chyba = {
            "typ": type(e).__name__,
            "zprava": str(e.msg),
            "radek": e.lineno,
            "sloupec": e.offset,
            "text_radku": e.text,
        }
    except PrilisMocVystupu:
        chyba = {"typ": "PrilisMocVystupu", "zprava": ""}
    except DosloVstupu as e:
        chyba = {"typ": "DosloVstupu", "zprava": "", "radek": _radek_chyby(e)}
    except SystemExit:
        pass
    except BaseException as e:
        try:
            zprava = str(e)
        except BaseException:
            zprava = ""
        chyba = {
            "typ": type(e).__name__,
            "zprava": zprava,
            "radek": _radek_chyby(e),
            "jmeno": getattr(e, "name", None) if isinstance(e, (NameError, AttributeError)) else None,
        }
    finally:
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__
        builtins.input = puvodni_input

    return {"vystup": vystup.text(), "chyba": chyba, "promenne": _promenne(prostredi)}


def main(cesta_zadani):
    with open(cesta_zadani, encoding="utf-8") as soubor:
        zadani = json.load(soubor)
    _omez_pamet()
    vysledek = spust(zadani["kod"], zadani.get("vstupy", []), zadani.get("nastav", {}))
    with open(zadani["vysledek"], "w", encoding="utf-8") as soubor:
        json.dump(vysledek, soubor, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
