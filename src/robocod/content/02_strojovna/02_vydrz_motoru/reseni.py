palivo_v_nadrzi = 900
spotreba_za_hodinu = 120

celych_hodin_letu = palivo_v_nadrzi // spotreba_za_hodinu
zbytek_paliva = palivo_v_nadrzi % spotreba_za_hodinu

print(f"Celých hodin letu: {celych_hodin_letu}")
print(f"Zbytek paliva v nádrži: {zbytek_paliva} l")
