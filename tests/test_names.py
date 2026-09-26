from robocod.engine import names
from robocod.engine.lint import zkontroluj_jmena


def druhy(radek, kod=None):
    jmena = names.definovana_jmena(kod if kod is not None else radek)
    tokeny, _ = names.rozloz_radek(radek, names.Stav(), jmena)
    return [(t.text, t.druh) for t in tokeny if t.druh != names.OPERATOR]


def test_slova_pythonu_a_jmena_hrace_se_lisi():
    kod = "for clen_posadky in posadka_lode:\n    print(clen_posadky)"
    prvni = druhy(kod.split("\n")[0], kod)
    assert prvni == [
        ("for", names.PYTHON),
        ("clen_posadky", names.TVOJE),
        ("in", names.PYTHON),
        ("posadka_lode", names.NEZNAME),  # nikde nevzniklo
    ]


def test_nezname_jmeno_a_vestavene_funkce():
    assert druhy('print(Ahoj, "Ahoj")') == [
        ("print", names.PYTHON),
        ("Ahoj", names.NEZNAME),
        ('"Ahoj"', names.TEXT),
    ]


def test_pojmenovany_parametr_a_metoda():
    kod = 'prikaz = input().lower()\nprint(prikaz, end="")'
    assert druhy(kod.split("\n")[0], kod) == [
        ("prikaz", names.TVOJE),
        ("input", names.PYTHON),
        ("lower", names.METODA),
    ]
    assert ("end", names.PYTHON) in druhy(kod.split("\n")[1], kod)


def test_fstring_barvi_vyrazy_uvnitr():
    kod = 'jmeno_lode = "Orion"\nprint(f"Loď {jmeno_lode} letí")'
    vysledek = druhy(kod.split("\n")[1], kod)
    assert ("jmeno_lode", names.TVOJE) in vysledek
    assert ('f"Loď {', names.TEXT) in vysledek


def test_match_je_slovo_pythonu_jen_na_zacatku_prikazu():
    kod = 'match prikaz:\n    case "a":\n        pass\n    case _:\n        pass\nmatch = 5'
    radky = kod.split("\n")
    assert druhy(radky[0], kod)[0] == ("match", names.PYTHON)
    assert druhy(radky[3], kod)[:2] == [("case", names.PYTHON), ("_", names.PYTHON)]
    assert druhy(radky[5], kod)[0] == ("match", names.TVOJE)


def test_viceradkovy_text():
    tokeny, stav = names.rozloz_radek('popis = """zacatek', names.Stav())
    assert stav.uvozovky == '"""'
    tokeny, stav = names.rozloz_radek('konec""" + 1', stav)
    assert tokeny[0].druh == names.TEXT and stav.uvozovky is None
    assert names.Stav.z_cisla(names.Stav('"""', 2).na_cislo()) == names.Stav('"""', 2)


def test_jmena_se_odhadnou_i_z_rozepsaneho_kodu():
    jmena = names.definovana_jmena("palivo = 5\nif palivo >\n")
    assert "palivo" in jmena.tvoje


def test_lint_odhali_matouci_jmena():
    problemy = zkontroluj_jmena("cisla = [1]\nfor cislo in cisla:\n    print(cislo)")
    assert any("obecné" in p for p in problemy)
    assert any("liší jen" in p for p in problemy)
    assert zkontroluj_jmena("posadka_lode = []\nfor clen_posadky in posadka_lode:\n    pass") == []
