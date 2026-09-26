"""Kontrola všech úloh: dají se vyřešit, startovní kód neprojde a jména jsou lidská."""

import pytest

from robocod.engine.checks import zkontroluj_bonus, zkontroluj_ulohu
from robocod.engine.content import nacti_obsah
from robocod.engine.lint import zkontroluj_jmena

OBSAH = nacti_obsah()
ULOHY = OBSAH.vsechny_ulohy()
ID = [u.klic for u in ULOHY]


def test_obsah_ma_tri_hratelne_kapitoly():
    hratelne = [k for k in OBSAH.kapitoly if not k.pripravujeme]
    assert [k.id for k in hratelne] == ["mustek", "strojovna", "komora"]
    assert len(ULOHY) == 14


@pytest.mark.parametrize("uloha", ULOHY, ids=ID)
def test_vzorove_reseni_projde(uloha):
    assert uloha.reseni_kod, "úloha musí mít reseni.py"
    kontrola = zkontroluj_ulohu(uloha, uloha.reseni_kod)
    assert kontrola.ok, kontrola.prvni_problem()


@pytest.mark.parametrize("uloha", ULOHY, ids=ID)
def test_startovni_kod_neprojde(uloha):
    assert not zkontroluj_ulohu(uloha, uloha.start_kod).ok


@pytest.mark.parametrize("uloha", [u for u in ULOHY if u.bonus], ids=[u.klic for u in ULOHY if u.bonus])
def test_bonus_jde_splnit_a_neni_zadarmo(uloha):
    soubor = uloha.slozka / "reseni_bonus.py"
    assert soubor.exists(), "úloha s bonusem musí mít reseni_bonus.py"
    kontrola = zkontroluj_bonus(uloha, soubor.read_text(encoding="utf-8"))
    assert kontrola.ok, kontrola.prvni_problem()
    assert not zkontroluj_bonus(uloha, uloha.reseni_kod).ok, "bonus nesmí projít už se základním řešením"


@pytest.mark.parametrize("uloha", ULOHY, ids=ID)
def test_jmena_v_ukazkovem_kodu_jsou_lidska(uloha):
    soubory = {"start.py": uloha.start_kod, "reseni.py": uloha.reseni_kod}
    bonus = uloha.slozka / "reseni_bonus.py"
    if bonus.exists():
        soubory["reseni_bonus.py"] = bonus.read_text(encoding="utf-8")
    for nazev, kod in soubory.items():
        assert zkontroluj_jmena(kod) == [], f"{nazev}: {zkontroluj_jmena(kod)}"


@pytest.mark.parametrize("uloha", ULOHY, ids=ID)
def test_prejmenovani_se_nebije_s_testy(uloha):
    if not (uloha.bonus and uloha.bonus.prejmenuj):
        return
    for test in uloha.testy + uloha.bonus.testy:
        assert uloha.bonus.prejmenuj not in test.nastav, "přejmenovávanou proměnnou nesmí test nastavovat"


@pytest.mark.parametrize("uloha", ULOHY, ids=ID)
def test_uloha_ma_tri_napovedy_a_odemyka_pojem(uloha):
    assert len(uloha.napovedy) == 3
    assert uloha.kodex
