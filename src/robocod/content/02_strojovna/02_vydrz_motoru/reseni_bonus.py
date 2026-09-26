palivo_v_nadrzi = 900
spotreba_za_hodinu = 120

celych_hodin_letu = palivo_v_nadrzi // spotreba_za_hodinu
zbytek_paliva = palivo_v_nadrzi % spotreba_za_hodinu
spotreba_za_minutu = spotreba_za_hodinu // 60
minut_navic = zbytek_paliva // spotreba_za_minutu

print(f"Celých hodin letu: {celych_hodin_letu}")
print(f"Zbytek paliva v nádrži: {zbytek_paliva} l")
print(f"Se zbytkem poletíme ještě {minut_navic} minut.")
