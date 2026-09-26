palivo_v_nadrzi = 40
litru_v_barelu = 10
pocet_barelu = int(input("Kolik barelů nakládáme? "))

palivo_po_nalozeni = palivo_v_nadrzi + pocet_barelu * litru_v_barelu

print(f"Po naložení bude v nádrži {palivo_po_nalozeni} litrů.")
