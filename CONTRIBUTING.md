# Jak přispět do Robocodu

Nejvíc pomůže nová úloha nebo celá kapitola. Úlohy jsou data – nemusíš rozumět kódu hry.

## Pravidla pojmenování (nejdůležitější)

Robocod existuje kvůli tomu, aby začátečník nikdy neviděl `for cislo in cisla`. Proto v ukázkovém
kódu (`start.py`, `reseni.py`, `reseni_bonus.py`) platí:

1. **Jméno říká, co v proměnné je**, z pohledu člověka: `zbyvajici_palivo`, `clen_posadky`,
   ne `x`, `cislo`, `hodnota`, `vysledek`, `seznam`, `data`.
2. **Žádná dvě jména, která se liší o jedno či dvě písmena** (`cislo` / `cisla`). Pro sadu
   a jednu věc z ní použij dvě různá slova: `for clen_posadky in posadka_lode`.
3. Malá písmena **bez diakritiky**, slova oddělená `_`, aspoň 4 znaky.

Pravidla hlídá `robocod.engine.lint` a testy – úloha, která je poruší, neprojde CI.

Texty pro hráče piš **v druhé osobě a genderově neutrálně** (přítomný čas, rozkazovací způsob):
„Vypiš…“, „Když to zvládneš…“, ne „Napsal jsi…“.

## Struktura úlohy

```
src/robocod/content/
  kodex.toml                    pojmy, které úlohy odemykají
  02_strojovna/
    kapitola.toml               nazev, popis (pripravujeme = true pro rozestavěnou)
    04_tankovani/
      uloha.toml
      start.py                  kód, který hráč dostane
      reseni.py                 vzorové řešení
      reseni_bonus.py           řešení bonusu (když úloha bonus má)
```

Pořadí určuje číslo na začátku názvu složky.

## uloha.toml

~~~toml
nazev = "Tankování"
pribeh = '''Co se na lodi stalo (mluví palubní počítač ORA).'''
zadani = '''
Vysvětlení nového pojmu a úkol. Podporuje **tučné**, *kurzívu*, `kód`, odrážky a bloky:

```
ukazka_kodu = 1          <- blok ``` je kód a barví se
```

```vystup
Takhle vypadá výpis      <- blok ```vystup je ukázka výpisu, nebarví se
```
'''
napovedy = ["směr", "konkrétní tip", "řešení"]   # vždy 3, od obecné po celé řešení
kodex = ["prevod_int"]                          # pojmy z kodex.toml, které úloha odemkne

[[testy]]                     # každý test je jedno spuštění programu
vstupy = ["3"]                # odpovědi pro input(), popořadě
nastav = { palivo_v_nadrzi = 0 }   # přepíše počáteční hodnotu proměnné (proti opisování výsledku)
vystup = '''...'''            # přesný výpis (mezery na koncích řádků se ignorují)
# vystup_zacina = '''...'''   # výpis musí začínat tímhle
# vystup_obsahuje = ["..."]   # výpis musí obsahovat tyhle kousky
# promenne = { palivo_po_nalozeni = 70 }   # hodnoty proměnných po skončení

[pozadavky]                   # kontrola kódu, ne výsledku
pouzij = ["int"]              # jména, klíčová slova, operátory (//, %, -=), "f-string", "komentar"
# nepouzij = ["..."]
# nesmi_obsahovat_text = ["70"]      # zákaz opsat výsledek do kódu (komentáře se nepočítají)
# musi_obsahovat_text = ["POPLACH"]
# min_komentaru = 2

[bonus]
popis = '''Co má hráč udělat navíc.'''
# prejmenuj = "pocet_clenu_posadky"   # bonus = přejmenovat proměnnou; testy pak přijmou nové jméno
# [[bonus.testy]] ...                 # vlastní testy bonusu (jinak platí testy úlohy)
# [bonus.pozadavky] ...               # požadavky navíc k požadavkům úlohy
~~~

Tipy:

- **`nastav`** je nejlepší obrana proti tomu, aby hráč výsledek opsal: program se spustí
  s jinými počátečními hodnotami a musí dát jiný výsledek.
- Odpovědi pro `input()` se ve výpisu objeví za otázkou, jako v terminálu
  (`Kolik barelů nakládáme? 3`).
- Startovní kód nesmí projít testy – hráč musí něco udělat.

## Kontrola před odesláním

```bash
pytest
```

Testy ověří, že vzorová řešení projdou, startovní kód ne, bonus se nedá splnit
základním řešením a jména dodržují pravidla.
