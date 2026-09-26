palivo_v_nadrzi = 40
litru_v_barelu = 10
pocet_barelu = int(input("Kolik barelů nakládáme? "))

pribylo_litru = pocet_barelu * litru_v_barelu
palivo_po_nalozeni = palivo_v_nadrzi + pribylo_litru

print(f"Přibylo {pribylo_litru} litrů.")
print(f"Po naložení bude v nádrži {palivo_po_nalozeni} litrů.")
