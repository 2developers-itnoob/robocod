# Robocod

**Oprav vesmírnou loď. Nauč se Python.**

Robocod je open source hra, která učí programovat v Pythonu od úplných základů. Celá je napsaná
v Pythonu a je v češtině.

Jsi údržbářský robot RC-7 na poškozené lodi Orion. Palubní počítač ORA po nárazu meteoritu
rozumí jen Pythonu – a loď opravíš jedině tak, že jí napíšeš správný kód.

## Proč Robocod

Kurzy programování často ukazují kód jako `for cislo in cisla:`. Začátečník pak neví, které slovo
patří Pythonu a které si jen někdo vymyslel – a proč se dvě jména liší jedním písmenem.
Robocod je postavený tak, aby tenhle zmatek nevznikl:

- **Dvě barvy slov.** Slova Pythonu (`print`, `if`, `for`) jsou oranžová, jména, která vymýšlíš ty
  (`zbyvajici_palivo`), jsou azurová. Neznámé jméno (překlep) se podtrhne červeně.
- **Vysvětlení pod myší.** Najeď na jakékoli slovo a hra řekne, co to je – a u tvých proměnných
  i to, co v nich bylo po posledním spuštění.
- **Lidská jména.** Žádné `x`, `cislo`, `hodnota`. Pravidlo hlídá automatický test, takže ho
  nemůže porušit žádná úloha.
- **Přejmenuj si to.** Bonusové výzvy tě nechají jména přejmenovat – a program funguje dál.
  Tak si ověříš, že jména jsou opravdu tvoje volba.
- **Chyby česky.** Místo tracebacku dostaneš vysvětlení, co se stalo, tip a odkaz na řádek.
  Původní anglická hláška zůstává vidět, aby ses ji časem naučil(a) číst.
- **Paměť programu.** Po každém spuštění vidíš, co zůstalo v proměnných a jakého je to typu.

## Hra

- **Mapa lodi** – každá paluba je jedna kapitola. Opravené systémy se rozsvěcují.
- **3 hvězdičky za úkol** – vyřešení, vyřešení bez nápovědy a splněný bonus.
- **Hodnosti** – Kadet → Technik → Inženýr → Navigátor → Kapitán.
- **Kodex** – sbírka pojmů, které jsi odemkl(a).
- **Simulátor** – volný režim, kde si můžeš zkoušet cokoli.

| Paluba | Učí | Stav |
|---|---|---|
| 1 · Komunikační můstek | `print`, komentáře, proměnné, f-stringy | hotovo (5 úkolů) |
| 2 · Strojovna | počítání, `//` a `%`, `input`, `int`, `float`, `round` | hotovo (5 úkolů) |
| 3 · Přechodová komora | `if` / `elif` / `else`, `and` / `or`, `match` | hotovo (4 úkoly) |
| 4 · Hydroponická zahrada | cykly a seznamy | připravujeme |
| 5 · Sklad součástek | text a slovníky | připravujeme |
| 6 · Dílna | funkce | připravujeme |
| 7 · Jádro robota | třídy a objekty | připravujeme |

## Instalace a spuštění

Potřebuješ Python 3.11 nebo novější.

```bash
git clone https://github.com/2developers-itnoob/robocod.git
cd robocod
python -m venv .venv
```

Aktivace prostředí – Windows:

```bash
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Instalace a spuštění:

```bash
pip install -e .
```

```bash
robocod
```

**Raspberry Pi a hraní odkudkoli přes vzdálenou plochu:** viz [docs/RASPBERRY_PI.md](docs/RASPBERRY_PI.md).

Postup hry se ukládá do `%APPDATA%\Robocod` (Windows), `~/.local/share/robocod` (Linux)
nebo `~/Library/Application Support/Robocod` (macOS).

## Jak to funguje uvnitř

```
src/robocod/
  engine/        jádro bez GUI – dá se testovat samostatně
    names.py     rozpozná slova Pythonu a jména hráče (srdce barev a vysvětlení)
    runner.py    spustí kód hráče v odděleném procesu s časovým limitem
    _harness.py  běží v tom odděleném procesu (jen standardní knihovna)
    checks.py    testy výstupu a proměnných + požadavky na kód (třeba „použij elif“)
    errors.py    překlad chyb Pythonu do lidské češtiny
    content.py   načítání kapitol a úloh
    progress.py  hvězdičky, XP, hodnosti, uložený kód
    lint.py      hlídač pojmenování v úlohách
  ui/            rozhraní v PySide6 (Qt)
  content/       kapitoly a úlohy – data, ne kód
```

Úlohy jsou obyčejné složky se soubory `uloha.toml`, `start.py` a `reseni.py`, takže nová kapitola
nepotřebuje žádný zásah do kódu hry. Jak přidat úlohu, popisuje [CONTRIBUTING.md](CONTRIBUTING.md).

## Testy

```bash
pip install -e ".[dev]"
```

```bash
pytest
```

Testy mimo jiné ověří, že každou úlohu jde vyřešit vzorovým řešením, že startovní kód neprojde
a že ukázkový kód dodržuje pravidla pojmenování.

## Licence

- Program: [MIT](LICENSE)
- Výukový obsah (texty úloh, příběh, Kodex, ukázkový kód): [CC BY-SA 4.0](LICENSE-CONTENT)

Pořadí témat vychází z běžných úvodních kurzů Pythonu. Všechny úlohy a texty jsou napsané nově
pro Robocod.
