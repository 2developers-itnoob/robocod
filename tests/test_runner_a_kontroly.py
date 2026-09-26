from robocod.engine.checks import normalizuj, popis_rozdilu, zkontroluj_pozadavky
from robocod.engine.content import Pozadavky
from robocod.engine.errors import preloz_chybu
from robocod.engine.runner import spust_kod


def test_vystup_vstupy_a_promenne():
    beh = spust_kod('jmeno = input("Jméno? ")\nprint(f"Ahoj {jmeno}")\npocet = 3', ["Jana"])
    assert beh.ok
    assert beh.vystup == "Jméno? Jana\nAhoj Jana\n"
    assert beh.promenne["pocet"].hodnota == 3
    assert beh.promenne["jmeno"].typ == "str"


def test_nekonecny_cyklus_se_zastavi():
    beh = spust_kod("while True:\n    pass", limit_s=1)
    assert beh.chyba.typ == "CasovyLimit"


def test_prilis_mnoho_vypisu():
    beh = spust_kod("while True:\n    print('x')")
    assert beh.chyba.typ == "PrilisMocVystupu"


def test_doslo_vstupu():
    beh = spust_kod("a1 = input()\na2 = input()", ["jen jedna"])
    assert beh.chyba.typ == "DosloVstupu"
    assert beh.chyba.radek == 2


def test_nastaveni_pocatecnich_hodnot():
    beh = spust_kod("palivo = 900\nprint(palivo // 2)", nastav={"palivo": 100})
    assert beh.vystup == "50\n"
    beh = spust_kod("print(1)", nastav={"palivo": 100})
    assert beh.chyba.typ == "ChybiPromenna" and beh.chyba.jmeno == "palivo"


def test_ceske_chyby():
    kod = "palivo = 5\nprint(paliv)"
    chyba = preloz_chybu(spust_kod(kod).chyba, kod)
    assert chyba.radek == 2
    assert "Nemyslíš `palivo`?" in chyba.vysvetleni

    kod = "if 5 > 3\n    print(1)"
    chyba = preloz_chybu(spust_kod(kod).chyba, kod)
    assert chyba.nadpis == "Chybí dvojtečka"

    kod = "rychlost = float(input())"
    chyba = preloz_chybu(spust_kod(kod, ["7,5"]).chyba, kod, ["7,5"])
    assert chyba.nadpis == "Desetinná čárka"

    kod = 'palivo = 40 + input("? ")'
    chyba = preloz_chybu(spust_kod(kod, ["3"]).chyba, kod, ["3"])
    assert chyba.nadpis == "Počítáš s textem"


def test_popis_rozdilu_vystupu():
    assert "velká a malá" in popis_rozdilu("Ahoj", "ahoj")
    assert "mezery" in popis_rozdilu("a b", "ab")
    assert "háčky" in popis_rozdilu("Kyslík", "Kyslik")
    assert "nic nevypsal" in popis_rozdilu("Ahoj", "")
    assert normalizuj("a  \r\nb\n\n") == "a\nb"


def test_pozadavky():
    kod = "# komentar\npalivo = 900 // 120\npalivo -= 1\nprint(f'{palivo}')"
    vysledky = zkontroluj_pozadavky(
        kod,
        Pozadavky(pouzij=["//", "-=", "f-string", "komentar", "print"], nepouzij=["%"], nesmi_obsahovat_text=["komentar"]),
    )
    assert all(v.ok for v in vysledky), [v.popis for v in vysledky if not v.ok]
    assert not zkontroluj_pozadavky("x = 1", Pozadavky(pouzij=["elif"]))[0].ok
