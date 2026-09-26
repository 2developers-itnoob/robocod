from robocod.engine.progress import HVEZDA_BEZ_NAPOVEDY, HVEZDA_BONUS, HVEZDA_VYRESENO, Postup


def test_vyreseni_hvezdy_xp_a_ulozeni(obsah, tmp_path):
    soubor = tmp_path / "postup.json"
    postup = Postup(soubor)
    prvni, druha = obsah.vsechny_ulohy()[:2]

    assert postup.je_odemcena(obsah, prvni)
    assert not postup.je_odemcena(obsah, druha)

    odmena = postup.zaznamenej_vyreseni(prvni)
    assert odmena.nove_hvezdy == [HVEZDA_VYRESENO, HVEZDA_BEZ_NAPOVEDY]
    assert odmena.xp == 150
    assert "print" in odmena.nove_pojmy
    assert postup.zaznamenej_vyreseni(prvni) is None
    assert postup.je_odemcena(obsah, druha)

    postup.zaznamenej_napovedu(druha.klic, 1)
    assert postup.zaznamenej_vyreseni(druha).nove_hvezdy == [HVEZDA_VYRESENO]
    assert postup.zaznamenej_bonus(druha).nove_hvezdy == [HVEZDA_BONUS]

    znovu = Postup(soubor)
    assert znovu.xp == 150 + 100 + 75
    assert znovu.hvezdy(druha.klic) == {HVEZDA_VYRESENO, HVEZDA_BONUS}
    assert znovu.hodnost() == "Technik"


def test_poskozeny_soubor_se_odlozi(tmp_path):
    soubor = tmp_path / "postup.json"
    soubor.write_text("{rozbité", encoding="utf-8")
    postup = Postup(soubor)
    assert postup.xp == 0
    assert (tmp_path / "postup.poskozeny.json").exists()
